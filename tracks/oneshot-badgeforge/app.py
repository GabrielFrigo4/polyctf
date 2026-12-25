"""BadgeForge: educational lab demonstrating server-side role validation."""
from __future__ import annotations
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DEFAULT_RECEIPT = "BADGE{client_state_must_never_be_trusted}"


class BadgeHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: object) -> None:
        return

    def do_POST(self) -> None:
        if self.path != "/api/badge":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        length = int(self.headers.get("Content-Length") or "0")
        body = json.loads((self.rfile.read(length) or b"{}").decode("utf-8"))
        role = str(body.get("role", "guest")).strip().lower()
        payload = {"name": str(body.get("name", "anon")), "role": role}
        if role == "auditor":
            payload["receipt"] = DEFAULT_RECEIPT
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def create_server(port: int = 8092) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), BadgeHandler)
