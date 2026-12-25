"""Minimal Sandbox HTTP target for PolyCTF oneshot-sandbox."""

from __future__ import annotations

import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


def _read_flag() -> str:
    flag_dir = Path(os.environ.get("POLYCTF_FLAG_DIR", "/var/lib/polyctf/oneshot-sandbox"))
    flag_path = flag_dir / "flag1.txt"
    if flag_path.is_file():
        return flag_path.read_text(encoding="utf-8").strip()
    return "POLYCTF{sandbox_ready}"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        if self.path == "/health":
            body = b'{"status":"ok","hint":"check response headers"}\n'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("X-Sandbox-Flag", _read_flag())
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        body = b"PolyCTF Sandbox Target. Try GET /health\n"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    port = int(os.environ.get("PORT", "8099"))
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
