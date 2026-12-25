"""VaultScope: educational lab on multi-tenant object authorization."""
from __future__ import annotations
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DEFAULT_RECEIPT = "VAULT{tenant_scope_bound_to_session_identity}"
REPORTS = {
    ("acme", "101"): {"id": "101", "tenant": "acme", "status": "ok"},
    ("audit-core", "900"): {"id": "900", "tenant": "audit-core", "receipt": DEFAULT_RECEIPT},
}


class VaultHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        if not self.path.startswith("/api/reports/"):
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        rep_id = self.path[len("/api/reports/") :].strip("/")
        tenant = (self.headers.get("X-Tenant-Id") or "acme").strip().lower()
        item = REPORTS.get((tenant, rep_id))
        if not item:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        raw = json.dumps(item).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


def create_server(port: int = 8093) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), VaultHandler)
