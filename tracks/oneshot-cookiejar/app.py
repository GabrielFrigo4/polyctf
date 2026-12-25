from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DEFAULT_RECEIPT = "COOKIE{signed_session_cookie_required}"


class CookieJarHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        return

    def _send(self, code: int, payload: dict[str, object]) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        if self.path == "/health":
            self._send(200, {"status": "ok", "service": "cookiejar"})
            return
        self._send(404, {"error": "not found"})

    def do_POST(self) -> None:
        if self.path != "/api/session":
            self._send(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length", "0") or "0")
        body = self.rfile.read(min(length, 4096))
        try:
            data = json.loads(body.decode("utf-8") or "{}")
        except ValueError:
            self._send(400, {"error": "invalid json"})
            return
        ok = (
            data.get("signed_hmac") is True
            and data.get("http_only") is True
            and data.get("same_site") in ("Lax", "Strict")
        )
        if not ok:
            self._send(400, {"status": "insecure", "hint": "Require signed_hmac, http_only, and SameSite Lax/Strict"})
            return
        self._send(200, {"status": "verified", "receipt": DEFAULT_RECEIPT})


def create_server(host: str = "127.0.0.1", port: int = 8096) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), CookieJarHandler)


if __name__ == "__main__":
    srv = create_server()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
