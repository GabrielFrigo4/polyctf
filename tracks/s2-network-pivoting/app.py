"""Self-contained zero-dependency HTTP lab for PolyCTF track s2-network-pivoting (Crossbridge)."""

from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DEFAULT_PORT = 8203
DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")
LEVEL_SPECS = [{'flag_file': 'flag1.txt', 'default_flag': 'POLYCTF{crossbridge-l1-pivot-topology}', 'path': '/api/l1/topology', 'full_path': '/api/l1/topology?segment=10.77.0.0/24', 'query': {'segment': '10.77.0.0/24'}, 'headers': {}, 'neg_path': '/api/l1/topology?segment=public', 'neg_headers': {}}, {'flag_file': 'flag2.txt', 'default_flag': 'POLYCTF{crossbridge-l2-firewall-order}', 'path': '/api/l2/firewall', 'full_path': '/api/l2/firewall?match=first-match-quick', 'query': {'match': 'first-match-quick'}, 'headers': {}, 'neg_path': '/api/l2/firewall?match=any', 'neg_headers': {}}, {'flag_file': 'flag3.txt', 'default_flag': 'POLYCTF{crossbridge-l3-pivot-target}', 'path': '/api/l3/target', 'full_path': '/api/l3/target', 'query': {}, 'headers': {'X-Pivot-Hop': 'crossbridge-tunnel-ok'}, 'neg_path': '/api/l3/target', 'neg_headers': {}}, {'flag_file': 'flag4.txt', 'default_flag': 'POLYCTF{crossbridge-l4-zerotrust-ssh}', 'path': '/api/l4/zerotrust', 'full_path': '/api/l4/zerotrust?default_deny=1&permit_open=127.0.0.1:8443', 'query': {'default_deny': '1', 'permit_open': '127.0.0.1:8443'}, 'headers': {}, 'neg_path': '/api/l4/zerotrust?default_deny=0', 'neg_headers': {}}]


def load_flag(flag_file: str, default_value: str, flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    candidate = base / flag_file
    if candidate.is_file():
        text = candidate.read_text(encoding="utf-8").strip()
        if text:
            return text
    return default_value


def create_server(port: int = DEFAULT_PORT, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP server modeling track s2-network-pivoting."""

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
                        "track": "s2-network-pivoting",
                        "codename": "Crossbridge",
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
