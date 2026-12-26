"""E2E verifier for PolyCTF track sandbox-pki."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path

TRACK_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TRACK_DIR))

import app as target_app  # noqa: E402


def _req(url: str, headers: dict[str, str] | None = None) -> tuple[int, str]:
    req = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        flag_dir = Path(tmp)
        expected = {}
        for idx in range(1, 5):
            fname = f"flag{idx}.txt"
            fval = f"POLYCTF{{verify-sandbox-pki-l{idx}-ok}}"
            (flag_dir / fname).write_text(fval + "\n", encoding="utf-8")
            expected[fname] = fval

        srv = target_app.create_server(port=0, flag_dir=flag_dir)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{port}"
            st, body = _req(f"{base}/nonexistent")
            assert st == 404, f"Expected 404, got {st}"
            for fval in expected.values():
                assert fval not in body, "Flag leaked on 404"

            checks = [
                (
                    "flag1.txt",
                    ("/api/l1/cert?san=wrong.local&issuer=self", {}),
                    ("/api/l1/cert?san=internal.trust.local&issuer=ca-internal", {}),
                ),
                (
                    "flag2.txt",
                    ("/api/l2/sandbox", {"X-Mount-Mode": "rw", "X-Runtime-Mode": "root"}),
                    ("/api/l2/sandbox", {"X-Mount-Mode": "ro", "X-Runtime-Mode": "rootless"}),
                ),
                (
                    "flag3.txt",
                    ("/api/l3/mtls", {"X-Key-Mode": "0644", "X-Client-Cert": "missing"}),
                    ("/api/l3/mtls", {"X-Key-Mode": "0600", "X-Client-Cert": "verified"}),
                ),
                (
                    "flag4.txt",
                    ("/api/l4/rotation?tls=TLS1.1&serial=A1B2C3", {}),
                    ("/api/l4/rotation?tls=TLS1.3&serial=D4E5F6", {}),
                ),
            ]

            for fname, (neg_p, neg_h), (pos_p, pos_h) in checks:
                st_neg, body_neg = _req(f"{base}{neg_p}", headers=neg_h)
                assert st_neg in (400, 401, 403), f"Negative guard failed for {fname}: {st_neg}"
                for fval in expected.values():
                    assert fval not in body_neg, f"Flag leaked on negative guard for {fname}"

                st_ok, body_ok = _req(f"{base}{pos_p}", headers=pos_h)
                assert st_ok == 200, f"Positive check failed for {fname}: {st_ok} {body_ok}"
                assert json.loads(body_ok).get("flag") == expected[fname], f"Flag mismatch for {fname}"

            print("PASS sandbox-pki: all negative guards and positive level checks verified")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
