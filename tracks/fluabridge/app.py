"""Loopback-only defensive audit service for the FluaBridge track (FreeBSD Lua/flua + Jail)."""

from __future__ import annotations

import json
import os
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")
TRACK_DIR = Path(__file__).resolve().parent


def _read_flag(flag_dir: Path, filename: str) -> str:
    path = (flag_dir / filename).resolve()
    if not path.is_relative_to(flag_dir.resolve()) or not path.is_file():
        return "POLYCTF{flag_missing}"
    return path.read_text(encoding="utf-8").strip()


def _load_bridge_policy() -> dict[str, Any]:
    return {
        "env_token": "flua-audit-readonly",
        "jail_name": "bridge0",
        "allowed_manifest": "etc/bridge/policy.conf",
    }


def _make_handler(flag_dir: Path) -> type[BaseHTTPRequestHandler]:
    policy = _load_bridge_policy()

    class FluaBridgeHandler(BaseHTTPRequestHandler):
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
                self._send_json(HTTPStatus.OK, {"ok": True, "track": "fluabridge", "runtime": "lua"})
                return
            if parsed.path == "/api/config":
                token = (self.headers.get("X-Bridge-Token") or "").strip()
                if token != policy["env_token"]:
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": "Invalid or missing X-Bridge-Token"})
                    return
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "level": 1,
                        "status": "audited",
                        "jail": policy["jail_name"],
                        "flag": _read_flag(flag_dir, "fluabridge_l1.flag"),
                    },
                )
                return
            if parsed.path == "/api/jail/manifest":
                jail = (qs.get("jail", [""])[0] or "").strip()
                manifest = (qs.get("path", [""])[0] or "").strip()
                if jail != policy["jail_name"] or manifest != policy["allowed_manifest"]:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid jail or canonical manifest path"})
                    return
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "level": 2,
                        "status": "verified",
                        "manifest": manifest,
                        "flag": _read_flag(flag_dir, "fluabridge_l2.flag"),
                    },
                )
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    return FluaBridgeHandler


def create_server(port: int = 0, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    resolved_flags = Path(flag_dir or os.environ.get("POLYCTF_FLAG_DIR") or DEFAULT_FLAG_DIR).resolve()
    return ThreadingHTTPServer(("127.0.0.1", port), _make_handler(resolved_flags))


def main() -> int:
    port = int(os.environ.get("PORT", "8510"))
    srv = create_server(port=port)
    print(f"FluaBridge listening on http://127.0.0.1:{srv.server_address[1]}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
