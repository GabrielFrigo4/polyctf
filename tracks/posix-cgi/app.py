"""Loopback-only defensive audit service for the POSIX CGI track (OpenBSD + C11 + POSIX sh)."""

from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")
ALLOWED_MODE = "audit"
POLICY_ID = "openbsd-cgi-strict-01"


def _read_flag(flag_dir: Path, filename: str) -> str:
    path = (flag_dir / filename).resolve()
    if not path.is_relative_to(flag_dir.resolve()) or not path.is_file():
        return "POLYCTF{flag_missing}"
    return path.read_text(encoding="utf-8").strip()


def _make_handler(flag_dir: Path) -> type[BaseHTTPRequestHandler]:
    class PosixCgiHandler(BaseHTTPRequestHandler):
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
                self._send_json(HTTPStatus.OK, {"ok": True, "track": "posix-cgi", "stack": "c11-cgi"})
                return
            if parsed.path == "/cgi-bin/status":
                mode = (qs.get("mode", [""])[0] or "").strip().lower()
                if mode != ALLOWED_MODE:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid CGI mode parameter"})
                    return
                self._send_json(
                    HTTPStatus.OK,
                    {"level": 1, "mode": mode, "flag": _read_flag(flag_dir, "posix_cgi_l1.flag")},
                )
                return
            if parsed.path == "/cgi-bin/policy":
                policy = (self.headers.get("X-CGI-Policy") or "").strip()
                if policy != POLICY_ID:
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "Missing or invalid X-CGI-Policy"})
                    return
                self._send_json(
                    HTTPStatus.OK,
                    {"level": 2, "policy": policy, "flag": _read_flag(flag_dir, "posix_cgi_l2.flag")},
                )
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    return PosixCgiHandler


def create_server(port: int = 0, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    resolved_flags = Path(flag_dir or os.environ.get("POLYCTF_FLAG_DIR") or DEFAULT_FLAG_DIR).resolve()
    return ThreadingHTTPServer(("127.0.0.1", port), _make_handler(resolved_flags))


def main() -> int:
    port = int(os.environ.get("PORT", "8530"))
    srv = create_server(port=port)
    print(f"POSIX CGI listening on http://127.0.0.1:{srv.server_address[1]}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
