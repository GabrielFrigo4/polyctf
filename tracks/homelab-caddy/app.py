"""Loopback-only defensive audit service for the HomeLab Caddy track (Devuan + Node.js + Caddy)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import urllib.request
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")
ALLOWED_PROXY_HOST = "lab-admin.internal"
METRICS_KEY = "caddy-ops-metrics"


def _read_flag(flag_dir: Path, filename: str) -> str:
    path = (flag_dir / filename).resolve()
    if not path.is_relative_to(flag_dir.resolve()) or not path.is_file():
        return "POLYCTF{flag_missing}"
    return path.read_text(encoding="utf-8").strip()


def _make_handler(flag_dir: Path) -> type[BaseHTTPRequestHandler]:
    class CaddyLabHandler(BaseHTTPRequestHandler):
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
                self._send_json(HTTPStatus.OK, {"ok": True, "track": "homelab-caddy", "proxy": "caddy"})
                return
            if parsed.path == "/internal/status":
                xfh = (self.headers.get("X-Forwarded-Host") or "").strip().lower()
                if xfh != ALLOWED_PROXY_HOST:
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "Untrusted X-Forwarded-Host"})
                    return
                self._send_json(
                    HTTPStatus.OK,
                    {"level": 1, "host": xfh, "flag": _read_flag(flag_dir, "homelab_caddy_l1.flag")},
                )
                return
            if parsed.path == "/api/metrics":
                key = (qs.get("key", [""])[0] or "").strip()
                if key != METRICS_KEY:
                    self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Missing or invalid metrics key"})
                    return
                self._send_json(
                    HTTPStatus.OK,
                    {"level": 2, "metrics": "active", "flag": _read_flag(flag_dir, "homelab_caddy_l2.flag")},
                )
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    return CaddyLabHandler


def create_server(port: int = 0, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    resolved_flags = Path(flag_dir or os.environ.get("POLYCTF_FLAG_DIR") or DEFAULT_FLAG_DIR).resolve()
    return ThreadingHTTPServer(("127.0.0.1", port), _make_handler(resolved_flags))


def main() -> int:
    port = int(os.environ.get("PORT", "8520"))
    srv = create_server(port=port)
    print(f"HomeLab Caddy listening on http://127.0.0.1:{srv.server_address[1]}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
