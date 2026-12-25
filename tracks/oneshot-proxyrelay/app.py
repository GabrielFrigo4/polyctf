from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

DEFAULT_RECEIPT = "PROXY{canonical_allowlist_host_verified}"
ALLOWED_HOSTS = frozenset({"hooks.internal.local"})


class ProxyRelayHandler(BaseHTTPRequestHandler):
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
            self._send(200, {"status": "ok", "service": "proxyrelay"})
            return
        self._send(404, {"error": "not found"})

    def do_POST(self) -> None:
        if self.path != "/api/relay":
            self._send(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length", "0") or "0")
        body = self.rfile.read(min(length, 4096))
        try:
            data = json.loads(body.decode("utf-8") or "{}")
        except ValueError:
            self._send(400, {"error": "invalid json"})
            return
        url = str(data.get("target_url", "")).strip()
        parsed = urlparse(url)
        valid = (
            parsed.scheme == "https"
            and parsed.hostname in ALLOWED_HOSTS
            and not parsed.username
            and not parsed.password
            and data.get("follow_redirects") is False
        )
        if not valid:
            self._send(400, {"status": "rejected", "hint": "Use canonical https://hooks.internal.local with follow_redirects=false"})
            return
        self._send(200, {"status": "verified", "receipt": DEFAULT_RECEIPT})


def create_server(host: str = "127.0.0.1", port: int = 8097) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), ProxyRelayHandler)


if __name__ == "__main__":
    srv = create_server()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
