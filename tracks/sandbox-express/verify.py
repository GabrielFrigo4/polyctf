"""End-to-end verifier for sandbox-express."""

from __future__ import annotations

import sys
import tempfile
import threading
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "app"))
import server as target_app  # noqa: E402


def main() -> int:
    expected = "POLYCTF{verify_sandbox_express_dynamic}"
    with tempfile.TemporaryDirectory() as tmp:
        flag_dir = Path(tmp)
        (flag_dir / "flag1.txt").write_text(expected + "\n", encoding="utf-8")

        srv = target_app.create_server(port=0, flag_dir=flag_dir)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            base = f"http://127.0.0.1:{port}"
            with urllib.request.urlopen(f"{base}/", timeout=5) as resp:
                assert resp.headers.get("X-Sandbox-Flag") is None
                assert expected not in resp.read().decode("utf-8", errors="replace")

            with urllib.request.urlopen(f"{base}/health", timeout=5) as resp:
                assert resp.headers.get("X-Sandbox-Flag") == expected

            print("PASS sandbox-express: negative guard and /health flag header verified")
            return 0
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
