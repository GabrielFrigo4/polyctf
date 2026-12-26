"""Loopback-only defensive audit service for the WireGuard Pivot track (NetBSD)."""

from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")
PEER_ID = "peer-audit-netbsd-01"
TRANSIT_IFACE = "wg0"
ALLOWED_SUBNET = "10.42.0.0/24"


def _read_flag(flag_dir: Path, filename: str) -> str:
    path = (flag_dir / filename).resolve()
    if not path.is_relative_to(flag_dir.resolve()) or not path.is_file():
        return "POLYCTF{flag_missing}"
    return path.read_text(encoding="utf-8").strip()


def _make_handler(flag_dir: Path) -> type[BaseHTTPRequestHandler]:
    class WireGuardHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(int(status))
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            qs = parse_qs(parsed.query)
            if parsed.path == "/health":
                self._send_json(HTTPStatus.OK, {"ok": True, "track": "network-wireguard-pivot"})
                return
            if parsed.path == "/api/tunnel/status":
                peer = (qs.get("peer", [""])[0] or "").strip()
                if peer != PEER_ID:
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "Unknown peer"})
                    return
                self._send_json(HTTPStatus.OK, {"level": 1, "peer": peer, "flag": _read_flag(flag_dir, "wg_pivot_l1.flag")})
                return
            if parsed.path == "/api/firewall/check":
                iface = (self.headers.get("X-Transit-Iface") or "").strip()
                if iface != TRANSIT_IFACE:
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "Invalid transit interface"})
                    return
                self._send_json(HTTPStatus.OK, {"level": 2, "iface": iface, "flag": _read_flag(flag_dir, "wg_pivot_l2.flag")})
                return
            if parsed.path == "/api/route/inspect":
                subnet = (qs.get("subnet", [""])[0] or "").strip()
                if subnet != ALLOWED_SUBNET:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Subnet outside allowed tunnel range"})
                    return
                self._send_json(HTTPStatus.OK, {"level": 3, "subnet": subnet, "flag": _read_flag(flag_dir, "wg_pivot_l3.flag")})
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    return WireGuardHandler


def create_server(port: int = 0, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    resolved_flags = Path(flag_dir or os.environ.get("POLYCTF_FLAG_DIR") or DEFAULT_FLAG_DIR).resolve()
    return ThreadingHTTPServer(("127.0.0.1", port), _make_handler(resolved_flags))


def main() -> int:
    srv = create_server(port=int(os.environ.get("PORT", "8550")))
    print(f"WireGuard Pivot listening on http://127.0.0.1:{srv.server_address[1]}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
