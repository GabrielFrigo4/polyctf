"""Antifragile verifier for PolyCTF track s3-freebsd-jailhouse: tests negative guards AND positive flag retrieval."""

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


def _request(url: str, headers: dict[str, str] | None = None) -> tuple[int, str]:
    req = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        flag_dir = Path(tmp)
        expected_flags: dict[str, str] = {}
        for idx, spec in enumerate(target_app.LEVEL_SPECS, start=1):
            val = f"POLYCTF{{verify-s3-freebsd-jailhouse-l{idx}-ok}}"
            (flag_dir / spec["flag_file"]).write_text(val + "\n", encoding="utf-8")
            expected_flags[spec["flag_file"]] = val

        srv = target_app.create_server(port=0, flag_dir=flag_dir)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{port}"
            st_404, body_404 = _request(f"{base}/nonexistent-guard")
            assert st_404 == 404, f"Expected 404, got {st_404}"
            for fval in expected_flags.values():
                assert fval not in body_404, "Flag leaked on 404"

            for spec in target_app.LEVEL_SPECS:
                neg_path = spec["neg_path"]
                neg_hdrs = spec["neg_headers"]
                st_neg, body_neg = _request(f"{base}{neg_path}", headers=neg_hdrs)
                assert st_neg in (400, 401, 403), f"Negative guard failed for {spec['path']}: {st_neg}"
                for fval in expected_flags.values():
                    assert fval not in body_neg, f"Flag leaked on negative guard for {spec['path']}"

                st_ok, body_ok = _request(f"{base}{spec['full_path']}", headers=spec["headers"])
                assert st_ok == 200, f"Positive check failed for {spec['full_path']}: {st_ok} {body_ok}"
                data = json.loads(body_ok)
                want = expected_flags[spec["flag_file"]]
                assert data.get("flag") == want, f"Flag mismatch: got {data.get('flag')!r}, want {want!r}"
            print("PASS s3-freebsd-jailhouse: all negative guards and positive level flags verified")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
