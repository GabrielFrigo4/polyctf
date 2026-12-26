"""Minimal Sandbox HTTP target for PolyCTF sandbox-express."""

from __future__ import annotations

import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DEFAULT_FLAG_DIR = Path("/var/lib/polyctf/sandbox-express")


def _read_flag(flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    flag_path = base / "flag1.txt"
    if flag_path.is_file():
        val = flag_path.read_text(encoding="utf-8").strip()
        if val:
            return val
    return "POLYCTF{sandbox_ready}"


def create_server(port: int = 8099, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP server for sandbox-express."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def do_GET(self) -> None:
            if self.path == "/health":
                body = b'{"status":"ok","hint":"check response headers"}\n'
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("X-Sandbox-Flag", _read_flag(flag_dir=flag_dir))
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

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main() -> None:
    port = int(os.environ.get("PORT", "8099"))
    srv = create_server(port=port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
