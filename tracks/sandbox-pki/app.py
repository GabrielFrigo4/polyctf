"""Runnable Python + Perl PKI validation lab for PolyCTF track sandbox-pki (Trust Vault)."""

from __future__ import annotations

import json
import os
import subprocess
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DEFAULT_PORT = 8401
DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")
TRACK_DIR = Path(__file__).resolve().parent
PERL_CHECK = TRACK_DIR / "pki_check.pl"


def load_flag(flag_file: str, default_value: str, flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    candidate = base / flag_file
    if candidate.is_file():
        text = candidate.read_text(encoding="utf-8").strip()
        if text:
            return text
    return default_value


def run_perl_policy(mode: str, arg1: str, arg2: str) -> bool:
    proc = subprocess.run(
        ["perl", str(PERL_CHECK), mode, arg1, arg2],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    return proc.returncode == 0 and proc.stdout.strip() == "OK"


def create_server(port: int = DEFAULT_PORT, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only PKI policy HTTP server backed by Perl helper checks."""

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
                        "track": "sandbox-pki",
                        "codename": "Trust Vault",
                        "stack": "perl-pki",
                        "routes": [
                            "/api/l1/cert",
                            "/api/l2/sandbox",
                            "/api/l3/mtls",
                            "/api/l4/rotation",
                        ],
                    },
                )
                return

            if parsed.path == "/api/l1/cert":
                san = qs.get("san", [""])[0].strip()
                issuer = qs.get("issuer", [""])[0].strip()
                if run_perl_policy("cert", san, issuer):
                    self._send_json(
                        HTTPStatus.OK,
                        {"ok": True, "level": "flag1.txt", "flag": load_flag("flag1.txt", "POLYCTF{pki-l1}", flag_dir)},
                    )
                    return
                self._send_json(HTTPStatus.FORBIDDEN, {"ok": False, "error": "cert_policy_denied"})
                return

            if parsed.path == "/api/l2/sandbox":
                mount = (self.headers.get("X-Mount-Mode") or "").strip()
                runtime = (self.headers.get("X-Runtime-Mode") or "").strip()
                if run_perl_policy("sandbox", mount, runtime):
                    self._send_json(
                        HTTPStatus.OK,
                        {"ok": True, "level": "flag2.txt", "flag": load_flag("flag2.txt", "POLYCTF{pki-l2}", flag_dir)},
                    )
                    return
                self._send_json(HTTPStatus.FORBIDDEN, {"ok": False, "error": "sandbox_policy_denied"})
                return

            if parsed.path == "/api/l3/mtls":
                key_mode = (self.headers.get("X-Key-Mode") or "").strip()
                client_state = (self.headers.get("X-Client-Cert") or "").strip()
                if run_perl_policy("mtls", key_mode, client_state):
                    self._send_json(
                        HTTPStatus.OK,
                        {"ok": True, "level": "flag3.txt", "flag": load_flag("flag3.txt", "POLYCTF{pki-l3}", flag_dir)},
                    )
                    return
                self._send_json(HTTPStatus.FORBIDDEN, {"ok": False, "error": "mtls_policy_denied"})
                return

            if parsed.path == "/api/l4/rotation":
                tls = qs.get("tls", [""])[0].strip()
                serial = qs.get("serial", [""])[0].strip()
                if not serial:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "serial_required"})
                    return
                if run_perl_policy("rotation", tls, serial):
                    self._send_json(
                        HTTPStatus.OK,
                        {"ok": True, "level": "flag4.txt", "flag": load_flag("flag4.txt", "POLYCTF{pki-l4}", flag_dir)},
                    )
                    return
                self._send_json(HTTPStatus.FORBIDDEN, {"ok": False, "error": "rotation_policy_denied"})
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
