"""Self-contained zero-dependency HTTP lab for PolyCTF track s4-binexp-matrix (BinExp Matrix)."""

from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DEFAULT_PORT = 8401
DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")
LEVEL_SPECS = [{'flag_file': 'flag1.txt', 'default_flag': 'POLYCTF{binexp-l1-stack-bounds}', 'path': '/api/b1', 'full_path': '/api/b1?input=POLYCTF_STACK_OK', 'query': {'input': 'POLYCTF_STACK_OK'}, 'headers': {}, 'neg_path': '/api/b1?input=AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA', 'neg_headers': {}}, {'flag_file': 'flag2.txt', 'default_flag': 'POLYCTF{binexp-l2-heap-session-tag}', 'path': '/api/b2', 'full_path': '/api/b2?tag=0x50435446&label=polyctf-slot', 'query': {'tag': '0x50435446', 'label': 'polyctf-slot'}, 'headers': {}, 'neg_path': '/api/b2?tag=0xdeadbeef&label=bad', 'neg_headers': {}}, {'flag_file': 'flag3.txt', 'default_flag': 'POLYCTF{binexp-l3-format-safe-echo}', 'path': '/api/b3', 'full_path': '/api/b3?input=POLYCTF_FMT_OK', 'query': {'input': 'POLYCTF_FMT_OK'}, 'headers': {}, 'neg_path': '/api/b3?input=%x%x%n', 'neg_headers': {}}, {'flag_file': 'flag4.txt', 'default_flag': 'POLYCTF{binexp-l4-sandbox-model}', 'path': '/api/b4', 'full_path': '/api/b4?mode=verify-sandbox', 'query': {'mode': 'verify-sandbox'}, 'headers': {}, 'neg_path': '/api/b4?mode=bypass', 'neg_headers': {}}]


def load_flag(flag_file: str, default_value: str, flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    candidate = base / flag_file
    if candidate.is_file():
        text = candidate.read_text(encoding="utf-8").strip()
        if text:
            return text
    return default_value


def create_server(port: int = DEFAULT_PORT, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP server modeling track s4-binexp-matrix."""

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
                        "track": "s4-binexp-matrix",
                        "codename": "BinExp Matrix",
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
