"""VaultScope: educational lab on multi-tenant object authorization."""

from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")
DEFAULT_RECEIPT = "VAULT{tenant_scope_bound_to_session_identity}"


def _read_receipt(flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    candidate = base / "audit_receipt.txt"
    if candidate.is_file():
        val = candidate.read_text(encoding="utf-8").strip()
        if val:
            return val
    return DEFAULT_RECEIPT


def create_server(port: int = 8093, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP server for vaultscope."""

    class VaultHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: object) -> None:
            return

        def do_GET(self) -> None:
            if not self.path.startswith("/api/reports/"):
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            rep_id = self.path[len("/api/reports/") :].strip("/")
            tenant = (self.headers.get("X-Tenant-Id") or "acme").strip().lower()
            reports: dict[tuple[str, str], dict[str, object]] = {
                ("acme", "101"): {"id": "101", "tenant": "acme", "status": "ok"},
                ("audit-core", "900"): {
                    "id": "900",
                    "tenant": "audit-core",
                    "receipt": _read_receipt(flag_dir=flag_dir),
                },
            }
            item = reports.get((tenant, rep_id))
            if not item:
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            raw = json.dumps(item).encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    return ThreadingHTTPServer(("127.0.0.1", port), VaultHandler)


if __name__ == "__main__":
    listen_port = int(os.environ.get("PORT", "8093"))
    srv = create_server(port=listen_port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
