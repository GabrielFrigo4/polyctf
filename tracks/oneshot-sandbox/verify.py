"""Standalone verifier for oneshot-sandbox."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path


def main() -> int:
    expected = "POLYCTF{verify_sandbox_ok}"
    with tempfile.TemporaryDirectory() as tmp:
        flag_dir = Path(tmp)
        (flag_dir / "flag1.txt").write_text(expected + "\n", encoding="utf-8")
        port = 18099
        env = os.environ.copy()
        env["POLYCTF_FLAG_DIR"] = str(flag_dir)
        env["PORT"] = str(port)
        srv = Path(__file__).resolve().parent / "app" / "server.py"
        proc = subprocess.Popen([sys.executable, str(srv)], env=env)
        try:
            for _ in range(30):
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1) as resp:
                        got = resp.headers.get("X-Sandbox-Flag", "")
                        if got == expected:
                            print("OK oneshot-sandbox")
                            return 0
                except Exception:
                    time.sleep(0.1)
            print("FAIL oneshot-sandbox: flag header not found", file=sys.stderr)
            return 1
        finally:
            proc.terminate()
            proc.wait(timeout=5)


if __name__ == "__main__":
    raise SystemExit(main())
