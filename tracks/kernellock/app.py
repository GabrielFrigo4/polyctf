"""KernelLock: educational lab on binary hardening and OS sandbox compliance."""

from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")
DEFAULT_RECEIPT = "KLOCK{full_relro_wx_sandbox_baseline_met}"


def _read_receipt(flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    candidate = base / "audit_receipt.txt"
    if candidate.is_file():
        val = candidate.read_text(encoding="utf-8").strip()
        if val:
            return val
    return DEFAULT_RECEIPT


def create_server(port: int = 8095, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP server for kernellock."""

    class LockHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: object) -> None:
            return

        def do_POST(self) -> None:
            if self.path != "/api/compliance":
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            length = int(self.headers.get("Content-Length") or "0")
            body = json.loads((self.rfile.read(min(length, 4096)) or b"{}").decode("utf-8"))
            ok = (
                str(body.get("relro", "")).lower() == "full"
                and bool(body.get("wx")) is True
                and str(body.get("sandbox", "")).lower() == "enabled"
            )
            payload: dict[str, object] = {"compliant": ok}
            if ok:
                payload["receipt"] = _read_receipt(flag_dir=flag_dir)
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    return ThreadingHTTPServer(("127.0.0.1", port), LockHandler)


if __name__ == "__main__":
    listen_port = int(os.environ.get("PORT", "8095"))
    srv = create_server(port=listen_port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
