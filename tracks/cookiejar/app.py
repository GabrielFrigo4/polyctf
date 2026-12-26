"""Loopback-only session cookie integrity audit service for CookieJar."""

from __future__ import annotations

import base64
import json
import os
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")


def _read_flag(flag_dir: Path, filename: str) -> str:
    path = (flag_dir / filename).resolve()
    if not path.is_relative_to(flag_dir.resolve()) or not path.is_file():
        return "POLYCTF{flag_missing}"
    return path.read_text(encoding="utf-8").strip()


def _make_handler(flag_dir: Path) -> type[BaseHTTPRequestHandler]:
    class CookieJarHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, status: HTTPStatus, payload: dict[str, Any], cookie: str | None = None) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(int(status))
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            if cookie:
                self.send_header("Set-Cookie", cookie)
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path == "/health":
                self._send_json(HTTPStatus.OK, {"ok": True, "track": "cookiejar"})
                return
            if parsed.path == "/login":
                token = base64.b64encode(json.dumps({"user": "guest", "role": "user"}).encode("utf-8")).decode("ascii")
                self._send_json(
                    HTTPStatus.OK,
                    {"user": "guest", "role": "user", "note": "Sessao emitida sem assinatura HMAC."},
                    cookie=f"session={token}; Path=/; HttpOnly",
                )
                return
            if parsed.path == "/admin":
                jar = SimpleCookie(self.headers.get("Cookie") or "")
                morsel = jar.get("session")
                if not morsel:
                    self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Missing session cookie"})
                    return
                try:
                    data = json.loads(base64.b64decode(morsel.value).decode("utf-8"))
                except Exception:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Malformed session cookie"})
                    return
                if data.get("role") != "admin":
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "Admin role required"})
                    return
                self._send_json(HTTPStatus.OK, {"role": "admin", "flag": _read_flag(flag_dir, "cookiejar_l1.flag")})
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    return CookieJarHandler


def create_server(port: int = 0, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    resolved_flags = Path(flag_dir or os.environ.get("POLYCTF_FLAG_DIR") or DEFAULT_FLAG_DIR).resolve()
    return ThreadingHTTPServer(("127.0.0.1", port), _make_handler(resolved_flags))


def main() -> int:
    srv = create_server(port=int(os.environ.get("PORT", "8096")))
    print(f"CookieJar listening on http://127.0.0.1:{srv.server_address[1]}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
