"""DaemonWatch: educational lab on Unix service configuration auditing."""
from __future__ import annotations
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

DEFAULT_RECEIPT = "WATCH{least_privilege_service_units_verified}"
UNITS = {
    "nginx": {"user": "www", "mode": "0640", "status": "hardened"},
    "telemetry-agent": {
        "user": "root",
        "mode": "0644",
        "config": "/etc/watch/agent.conf",
        "finding": "world-readable secret with root unit",
        "receipt": DEFAULT_RECEIPT,
    },
}


class WatchHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/api/units":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        unit = (parse_qs(parsed.query).get("unit") or ["nginx"])[0].strip().lower()
        item = UNITS.get(unit)
        if not item:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        raw = json.dumps({"unit": unit, **item}).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def create_server(port: int = 8094) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), WatchHandler)
