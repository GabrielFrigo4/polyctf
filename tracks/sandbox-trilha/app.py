"""Self-contained zero-dependency HTTP lab for sandbox-trilha (Primeiro Contato)."""

from __future__ import annotations

import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DEFAULT_PORT = 8091
DEFAULT_FLAG_DIR = Path("/var/lib/polyctf/sandbox-trilha")
DEFAULT_FLAG1 = "POLYCTF{sandbox-trilha-l1-header-welcome}"
DEFAULT_FLAG2 = "POLYCTF{sandbox-trilha-l2-status-artifact}"


def _read_flag(flag_file: str, fallback: str, flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    candidate = base / flag_file
    if candidate.is_file():
        val = candidate.read_text(encoding="utf-8").strip()
        if val:
            return val
    return fallback


def create_server(port: int = DEFAULT_PORT, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP server for sandbox-trilha."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def do_GET(self) -> None:
            if self.path == "/":
                flag1 = _read_flag("flag1.txt", DEFAULT_FLAG1, flag_dir=flag_dir)
                body = b"Bem-vindo a Trilha Sandbox! Inspecione os cabecalhos HTTP e /status.txt.\n"
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("X-Sandbox-Flag", flag1)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path == "/status.txt":
                flag2 = _read_flag("flag2.txt", DEFAULT_FLAG2, flag_dir=flag_dir)
                body = f"status=online\nartifact_flag={flag2}\n".encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            body = b"Not Found\n"
            self.send_response(HTTPStatus.NOT_FOUND)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    listen_port = int(os.environ.get("PORT", str(DEFAULT_PORT)))
    srv = create_server(port=listen_port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
