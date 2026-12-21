"""Hardened loopback-only HTTP server and JSON API for PolyCTF Web UI."""

from __future__ import annotations

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from polyctf.core.engine import PolyCTFEngine
from polyctf.core.images import load_image_catalog
from polyctf.core.security import PolyCTFSecurityError, ensure_loopback_host, validate_port

STATIC_DIR = Path(__file__).resolve().parent / "static"
MAX_BODY_BYTES = 65536
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
}
CSP_HEADER = (
    "default-src 'none'; script-src 'self'; style-src 'self'; "
    "img-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'self'"
)


class PolyCTFHTTPServer(ThreadingHTTPServer):
    """ThreadingHTTPServer bound strictly to 127.0.0.1 holding a PolyCTFEngine."""

    allow_reuse_address = True

    def __init__(self, port: int, engine: PolyCTFEngine, bind_host: str = "127.0.0.1") -> None:
        host = ensure_loopback_host(bind_host)
        clean_port = 0 if port == 0 else validate_port(port, "port")
        self.engine = engine
        super().__init__((host, clean_port), PolyCTFHandler)

    @property
    def bound_port(self) -> int:
        """Return the active TCP port bound on 127.0.0.1."""
        return int(self.server_address[1])


class PolyCTFHandler(BaseHTTPRequestHandler):
    """Request handler enforcing Host allowlist, CSRF guard, CSP, and JSON API."""

    server: PolyCTFHTTPServer

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _allowed_hosts(self) -> set[str]:
        port = self.server.bound_port
        return {f"127.0.0.1:{port}", f"localhost:{port}", "127.0.0.1", "localhost"}

    def _check_host(self) -> bool:
        host = (self.headers.get("Host") or "").strip().lower()
        if host not in self._allowed_hosts():
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Invalid Host header"})
            return False
        return True

    def _check_csrf(self) -> bool:
        if self.headers.get("X-PolyCTF-Request") != "1":
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Missing X-PolyCTF-Request header"})
            return False
        origin = self.headers.get("Origin")
        if origin:
            parsed = urlparse(origin)
            if parsed.scheme != "http" or parsed.netloc.lower() not in self._allowed_hosts():
                self._send_json(HTTPStatus.FORBIDDEN, {"error": "Forbidden Origin"})
                return False
        return True

    def _send_security_headers(self) -> None:
        self.send_header("Content-Security-Policy", CSP_HEADER)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")

    def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(int(status))
        self._send_security_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_static(self, filename: str) -> None:
        target = (STATIC_DIR / filename).resolve()
        if not target.is_relative_to(STATIC_DIR.resolve()) or not target.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Asset not found"})
            return
        data = target.read_bytes()
        ctype = CONTENT_TYPES.get(target.suffix, "application/octet-stream")
        self.send_response(int(HTTPStatus.OK))
        self._send_security_headers()
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or "0")
        if length < 0 or length > MAX_BODY_BYTES:
            raise PolyCTFSecurityError("Request body exceeds 64 KiB limit")
        raw = self.rfile.read(length) if length else b"{}"
        parsed = json.loads(raw.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError("JSON body must be an object")
        return parsed

    def do_GET(self) -> None:
        """Serve static Web UI assets and read-only JSON API endpoints."""
        if not self._check_host():
            return
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._send_static("index.html")
            return
        if path in ("/app.css", "/app.js"):
            self._send_static(path.lstrip("/"))
            return
        try:
            if path == "/api/doctor":
                self._send_json(HTTPStatus.OK, self.server.engine.run_doctor())
                return
            if path == "/api/tracks":
                catalog = {k: v.to_dict() for k, v in load_image_catalog().items()}
                tracks = [t.to_dict() for t in self.server.engine.list_tracks()]
                self._send_json(HTTPStatus.OK, {"tracks": tracks, "os_catalog": catalog})
                return
            if path.startswith("/api/tracks/"):
                track_id = path[len("/api/tracks/") :].strip("/")
                self._send_json(HTTPStatus.OK, self.server.engine.get_track(track_id).to_dict())
                return
            if path == "/api/state":
                self._send_json(HTTPStatus.OK, self.server.engine.state_snapshot())
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found"})
        except (PolyCTFSecurityError, KeyError, ValueError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

    def do_POST(self) -> None:
        """Handle CSRF-protected VM lifecycle and flag submission mutations."""
        if not self._check_host() or not self._check_csrf():
            return
        path = urlparse(self.path).path
        try:
            body = self._read_json_body()
            if path == "/api/vm/up":
                res = self.server.engine.up_vm(
                    track_id=str(body.get("track_id", "")),
                    os_id=str(body.get("os_id", "")),
                    dry_run=bool(body.get("dry_run", False)),
                )
                self._send_json(HTTPStatus.OK, res)
                return
            if path == "/api/vm/down":
                res = self.server.engine.down_vm(
                    track_id=str(body.get("track_id", "")),
                    os_id=str(body.get("os_id", "")),
                )
                self._send_json(HTTPStatus.OK, res)
                return
            if path == "/api/vm/reset":
                res = self.server.engine.reset_vm(
                    track_id=str(body.get("track_id", "")),
                    os_id=str(body.get("os_id", "")),
                    dry_run=bool(body.get("dry_run", False)),
                )
                self._send_json(HTTPStatus.OK, res)
                return
            if path == "/api/flags/submit":
                res = self.server.engine.submit_flag(
                    track_id=str(body.get("track_id", "")),
                    os_id=str(body.get("os_id", "")),
                    level=body.get("level"),
                    flag=str(body.get("flag", "")),
                )
                self._send_json(HTTPStatus.OK, res)
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found"})
        except (PolyCTFSecurityError, KeyError, FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})


def create_web_server(
    engine: PolyCTFEngine | None = None,
    port: int = 8787,
    bind_host: str = "127.0.0.1",
) -> PolyCTFHTTPServer:
    """Create a configured loopback-only PolyCTFHTTPServer instance."""
    return PolyCTFHTTPServer(port=port, engine=engine or PolyCTFEngine(), bind_host=bind_host)


def run_web_server(engine: PolyCTFEngine | None = None, port: int = 8787) -> None:
    """Start the local PolyCTF Web UI server until interrupted."""
    server = create_web_server(engine=engine, port=port, bind_host="127.0.0.1")
    print(f"PolyCTF Web UI listening at http://127.0.0.1:{server.bound_port} (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
