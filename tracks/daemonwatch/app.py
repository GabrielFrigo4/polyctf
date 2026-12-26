"""DaemonWatch: educational lab on Unix service configuration auditing."""

from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")
DEFAULT_RECEIPT = "WATCH{least_privilege_service_units_verified}"


def _read_receipt(flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    candidate = base / "audit_receipt.txt"
    if candidate.is_file():
        val = candidate.read_text(encoding="utf-8").strip()
        if val:
            return val
    return DEFAULT_RECEIPT


def create_server(port: int = 8094, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP server for daemonwatch."""

    class WatchHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: object) -> None:
            return

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path != "/api/units":
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            unit = (parse_qs(parsed.query).get("unit") or ["nginx"])[0].strip().lower()
            units: dict[str, dict[str, object]] = {
                "nginx": {"user": "www", "mode": "0640", "status": "hardened"},
                "telemetry-agent": {
                    "user": "root",
                    "mode": "0644",
                    "config": "/etc/watch/agent.conf",
                    "finding": "world-readable secret with root unit",
                    "receipt": _read_receipt(flag_dir=flag_dir),
                },
            }
            item = units.get(unit)
            if not item:
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            raw = json.dumps({"unit": unit, **item}).encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    return ThreadingHTTPServer(("127.0.0.1", port), WatchHandler)


if __name__ == "__main__":
    listen_port = int(os.environ.get("PORT", "8094"))
    srv = create_server(port=listen_port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
