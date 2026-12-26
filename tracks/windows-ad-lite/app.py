"""Cross-platform loopback-only defensive audit simulation for the Windows AD Lite track."""

from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")
SMB_SHARE = "AuditPublic"
SPN_NAME = "SVC/audit-portal.lab.local"
TASK_NAME = "PolyCTF-AuditSync"


def _read_flag(flag_dir: Path, filename: str) -> str:
    path = (flag_dir / filename).resolve()
    if not path.is_relative_to(flag_dir.resolve()) or not path.is_file():
        return "POLYCTF{flag_missing}"
    return path.read_text(encoding="utf-8").strip()


def _make_handler(flag_dir: Path) -> type[BaseHTTPRequestHandler]:
    class WindowsAdHandler(BaseHTTPRequestHandler):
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
                self._send_json(HTTPStatus.OK, {"ok": True, "track": "windows-ad-lite"})
                return
            if parsed.path == "/api/smb/share":
                name = (qs.get("name", [""])[0] or "").strip()
                if name != SMB_SHARE:
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "Unknown SMB share"})
                    return
                self._send_json(HTTPStatus.OK, {"level": 1, "share": name, "flag": _read_flag(flag_dir, "win_ad_l1.flag")})
                return
            if parsed.path == "/api/ad/spn":
                spn = (qs.get("spn", [""])[0] or "").strip()
                if spn != SPN_NAME:
                    self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Invalid SPN"})
                    return
                self._send_json(HTTPStatus.OK, {"level": 2, "spn": spn, "flag": _read_flag(flag_dir, "win_ad_l2.flag")})
                return
            if parsed.path == "/api/tasks/acl":
                task = (self.headers.get("X-Task-Name") or "").strip()
                if task != TASK_NAME:
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "Invalid task name"})
                    return
                self._send_json(HTTPStatus.OK, {"level": 3, "task": task, "flag": _read_flag(flag_dir, "win_ad_l3.flag")})
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    return WindowsAdHandler


def create_server(port: int = 0, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    resolved_flags = Path(flag_dir or os.environ.get("POLYCTF_FLAG_DIR") or DEFAULT_FLAG_DIR).resolve()
    return ThreadingHTTPServer(("127.0.0.1", port), _make_handler(resolved_flags))


def main() -> int:
    srv = create_server(port=int(os.environ.get("PORT", "8560")))
    print(f"Windows AD Lite listening on http://127.0.0.1:{srv.server_address[1]}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
