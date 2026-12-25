"""Self-contained zero-dependency HTTP lab for PolyCTF track s3-openbsd-pledge (OpenBSD Pledge)."""

from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DEFAULT_PORT = 8302
DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")
LEVEL_SPECS = [{'flag_file': 'flag1.txt', 'default_flag': 'POLYCTF{openbsd-l1-httpd-chroot}', 'path': '/api/l1/httpd', 'full_path': '/api/l1/httpd?chroot=/var/www&traversal=blocked', 'query': {'chroot': '/var/www', 'traversal': 'blocked'}, 'headers': {}, 'neg_path': '/api/l1/httpd?chroot=/', 'neg_headers': {}}, {'flag_file': 'flag2.txt', 'default_flag': 'POLYCTF{openbsd-l2-pledge-unveil}', 'path': '/api/l2/pledge', 'full_path': '/api/l2/pledge?promises=stdio,rpath&unveil=/var/www:r', 'query': {'promises': 'stdio,rpath', 'unveil': '/var/www:r'}, 'headers': {}, 'neg_path': '/api/l2/pledge?promises=all', 'neg_headers': {}}, {'flag_file': 'flag3.txt', 'default_flag': 'POLYCTF{openbsd-l3-doas-strict}', 'path': '/api/l3/doas', 'full_path': '/api/l3/doas?mode=0600&nopass=0', 'query': {'mode': '0600', 'nopass': '0'}, 'headers': {}, 'neg_path': '/api/l3/doas?mode=0666', 'neg_headers': {}}, {'flag_file': 'flag4.txt', 'default_flag': 'POLYCTF{openbsd-l4-pf-default-deny}', 'path': '/api/l4/pf', 'full_path': '/api/l4/pf?block_all=1&scrub=1', 'query': {'block_all': '1', 'scrub': '1'}, 'headers': {}, 'neg_path': '/api/l4/pf?block_all=0', 'neg_headers': {}}]


def load_flag(flag_file: str, default_value: str, flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    candidate = base / flag_file
    if candidate.is_file():
        text = candidate.read_text(encoding="utf-8").strip()
        if text:
            return text
    return default_value


def create_server(port: int = DEFAULT_PORT, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP server modeling track s3-openbsd-pledge."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def _send_json(self, status: int, payload: dict[str, object]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path in ("/", "/health"):
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "track": "s3-openbsd-pledge",
                        "codename": "OpenBSD Pledge",
                        "levels": [spec["path"] for spec in LEVEL_SPECS],
                    },
                )
                return

            qs = parse_qs(parsed.query)
            for spec in LEVEL_SPECS:
                if parsed.path != spec["path"]:
                    continue
                expected_qs = spec["query"]
                expected_hdrs = spec["headers"]
                qs_ok = all(qs.get(k, [""])[0] == v for k, v in expected_qs.items())
                hdr_ok = all(
                    (self.headers.get(k) or "").strip() == v for k, v in expected_hdrs.items()
                )
                if qs_ok and hdr_ok:
                    flag_val = load_flag(spec["flag_file"], spec["default_flag"], flag_dir=flag_dir)
                    self._send_json(
                        HTTPStatus.OK,
                        {"ok": True, "level": spec["flag_file"], "flag": flag_val},
                    )
                    return
                self._send_json(
                    HTTPStatus.FORBIDDEN,
                    {"ok": False, "error": "access_or_policy_check_failed"},
                )
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not_found"})

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    listen_port = int(os.environ.get("PORT", str(DEFAULT_PORT)))
    srv = create_server(port=listen_port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
