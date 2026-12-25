"""Antifragile verifier for sandbox-trilha."""

from __future__ import annotations

import sys
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path

TRACK_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TRACK_DIR))

import app as target_app  # noqa: E402


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        flag_dir = Path(tmp)
        f1 = "POLYCTF{verify-sandbox-trilha-l1}"
        f2 = "POLYCTF{verify-sandbox-trilha-l2}"
        (flag_dir / "flag1.txt").write_text(f1 + "\n", encoding="utf-8")
        (flag_dir / "flag2.txt").write_text(f2 + "\n", encoding="utf-8")

        srv = target_app.create_server(port=0, flag_dir=flag_dir)
        port = srv.server_address[1]
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{port}"
            try:
                urllib.request.urlopen(f"{base}/unknown", timeout=5)
                raise AssertionError("Expected 404 on /unknown")
            except urllib.error.HTTPError as exc:
                assert exc.code == 404
                body_404 = exc.read().decode("utf-8", errors="replace")
                assert f1 not in body_404 and f2 not in body_404

            with urllib.request.urlopen(f"{base}/", timeout=5) as resp:
                assert resp.status == 200
                assert resp.headers.get("X-Sandbox-Flag") == f1

            with urllib.request.urlopen(f"{base}/status.txt", timeout=5) as resp:
                assert resp.status == 200
                body = resp.read().decode("utf-8")
                assert f2 in body

            print("PASS sandbox-trilha: L1 header and L2 /status.txt verified")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
