"""Runnable Python + POSIX sh policy audit service for PolyCTF track lpe-arena (Inside Wire)."""

from __future__ import annotations

import json
import os
import subprocess
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DEFAULT_PORT = 8501
DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")
TRACK_DIR = Path(__file__).resolve().parent
AUDIT_HELPER = TRACK_DIR / "audit_helper.sh"


def load_flag(flag_file: str, default_value: str, flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    candidate = base / flag_file
    if candidate.is_file():
        text = candidate.read_text(encoding="utf-8").strip()
        if text:
            return text
    return default_value


def run_posix_audit(mode: str, arg1: str, arg2: str) -> bool:
    proc = subprocess.run(
        ["sh", str(AUDIT_HELPER), mode, arg1, arg2],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    return proc.returncode == 0 and proc.stdout.strip() == "OK"


def create_server(port: int = DEFAULT_PORT, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only privilege-boundary audit HTTP server backed by POSIX sh."""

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
            qs = parse_qs(parsed.query)

            if parsed.path in ("/", "/health"):
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "track": "lpe-arena",
                        "codename": "Inside Wire",
                        "stack": "python-sh",
                        "routes": [
                            "/api/l1/delegation",
                            "/api/l2/scheduler",
                            "/api/l3/capabilities",
                            "/api/l4/hardening",
                        ],
                    },
                )
                return

            if parsed.path == "/api/l1/delegation":
                env_pol = qs.get("env", [""])[0].strip()
                args_pol = qs.get("args", [""])[0].strip()
                if run_posix_audit("delegation", env_pol, args_pol):
                    self._send_json(
                        HTTPStatus.OK,
                        {"ok": True, "level": "flag1.txt", "flag": load_flag("flag1.txt", "POLYCTF{lpe-l1}", flag_dir)},
                    )
                    return
                self._send_json(HTTPStatus.FORBIDDEN, {"ok": False, "error": "delegation_audit_denied"})
                return

            if parsed.path == "/api/l2/scheduler":
                mode_pol = (self.headers.get("X-Script-Mode") or "").strip()
                path_pol = (self.headers.get("X-Path-Policy") or "").strip()
                if run_posix_audit("scheduler", mode_pol, path_pol):
                    self._send_json(
                        HTTPStatus.OK,
                        {"ok": True, "level": "flag2.txt", "flag": load_flag("flag2.txt", "POLYCTF{lpe-l2}", flag_dir)},
                    )
                    return
                self._send_json(HTTPStatus.FORBIDDEN, {"ok": False, "error": "scheduler_audit_denied"})
                return

            if parsed.path == "/api/l3/capabilities":
                cap_pol = (self.headers.get("X-Cap-Scope") or "").strip()
                mount_pol = (self.headers.get("X-Mount-Flag") or "").strip()
                if run_posix_audit("capabilities", cap_pol, mount_pol):
                    self._send_json(
                        HTTPStatus.OK,
                        {"ok": True, "level": "flag3.txt", "flag": load_flag("flag3.txt", "POLYCTF{lpe-l3}", flag_dir)},
                    )
                    return
                self._send_json(HTTPStatus.FORBIDDEN, {"ok": False, "error": "capabilities_audit_denied"})
                return

            if parsed.path == "/api/l4/hardening":
                exec_pol = (self.headers.get("X-Exec-Flag") or "").strip()
                priv_pol = (self.headers.get("X-Priv-Guard") or "").strip()
                if run_posix_audit("hardening", exec_pol, priv_pol):
                    self._send_json(
                        HTTPStatus.OK,
                        {"ok": True, "level": "flag4.txt", "flag": load_flag("flag4.txt", "POLYCTF{lpe-l4}", flag_dir)},
                    )
                    return
                self._send_json(HTTPStatus.FORBIDDEN, {"ok": False, "error": "hardening_audit_denied"})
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
