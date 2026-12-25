"""KernelLock: educational lab on binary hardening and OS sandbox compliance."""
from __future__ import annotations
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DEFAULT_RECEIPT = "KLOCK{full_relro_wx_sandbox_baseline_met}"


class LockHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: object) -> None:
        return

    def do_POST(self) -> None:
        if self.path != "/api/compliance":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        length = int(self.headers.get("Content-Length") or "0")
        body = json.loads((self.rfile.read(length) or b"{}").decode("utf-8"))
        ok = (
            str(body.get("relro", "")).lower() == "full"
            and bool(body.get("wx")) is True
            and str(body.get("sandbox", "")).lower() == "enabled"
        )
        payload = {"compliant": ok}
        if ok:
            payload["receipt"] = DEFAULT_RECEIPT
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def create_server(port: int = 8095) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), LockHandler)
