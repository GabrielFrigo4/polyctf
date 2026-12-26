"""End-to-end verification for the ElfAudit track."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import app as target_app  # noqa: E402


def _post(url: str, payload: dict) -> tuple[int, str]:
    raw = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=raw, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        flag_dir = Path(tmp)
        want = "ELFAUD{verify_elfaudit_ok}"
        (flag_dir / "elfaudit_l1.flag").write_text(want + "\n", encoding="utf-8")
        srv = target_app.create_server(port=0, flag_dir=flag_dir)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{port}"
            st, body = _post(f"{base}/api/release-gate", {"pie": True, "nx": True})
            assert st == 403 and want not in body, f"Negative guard failed: {st}"

            st, body = _post(
                f"{base}/api/release-gate",
                {"pie": True, "nx": True, "canary": True, "full_relro": True, "seccomp": True},
            )
            assert st == 200 and json.loads(body).get("flag") == want, "Positive check failed"
            print("PASS elfaudit: L1 verified")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
