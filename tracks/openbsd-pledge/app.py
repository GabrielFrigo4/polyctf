"""Runnable loopback lab for PolyCTF track openbsd-pledge (Pledge & Iron)."""

from __future__ import annotations

import json
import os
import posixpath
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DEFAULT_PORT = 8302
DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")

DOAS_RULES: list[dict[str, object]] = [
    {"action": "permit", "user": "ops", "as": "root", "cmd": "/usr/sbin/rcctl", "args": "reload httpd"},
    {"action": "permit", "user": "auditor", "as": "root", "cmd": "/bin/sh", "args": ""},
]

CHROOT_FILES = {
    "/index.html": "OpenBSD httpd chroot OK",
    "/internal/relay-status": "__FLAG1__",
}


def load_flag(flag_file: str, default_value: str, flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    candidate = base / flag_file
    if candidate.is_file():
        text = candidate.read_text(encoding="utf-8").strip()
        if text:
            return text
    return default_value


def httpd_fetch(req_path: str, relay_profile: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    normalized = posixpath.normpath("/" + req_path.lstrip("/"))
    if ".." in req_path:
        return HTTPStatus.FORBIDDEN, {"ok": False, "error": "chroot_escape_blocked"}
    content = CHROOT_FILES.get(normalized)
    if content is None:
        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "not_found_in_chroot"}
    if normalized == "/internal/relay-status":
        if relay_profile != "trusted-relay":
            return HTTPStatus.FORBIDDEN, {"ok": False, "error": "relay_header_required"}
        return HTTPStatus.OK, {
            "ok": True,
            "path": normalized,
            "flag": load_flag("flag1.txt", "POLYCTF{openbsd-l1-httpd-relay}", flag_dir),
        }
    return HTTPStatus.OK, {"ok": True, "path": normalized, "content": content}


def eval_pledge(promises_raw: str, unveil_raw: str, syscall: str, path: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    promises = {p.strip() for p in promises_raw.split(",") if p.strip()}
    if not promises.issubset({"stdio", "rpath"}):
        return HTTPStatus.FORBIDDEN, {"ok": False, "error": "excess_pledge_promises"}
    if syscall in ("execve", "write", "socket"):
        return HTTPStatus.FORBIDDEN, {"ok": False, "error": "pledge_violation"}
    if unveil_raw != "/var/lib/polyctf:r":
        return HTTPStatus.FORBIDDEN, {"ok": False, "error": "unveil_too_broad_or_invalid"}
    if syscall == "open" and path == "/var/lib/polyctf/flag2.txt" and {"stdio", "rpath"} == promises:
        return HTTPStatus.OK, {
            "ok": True,
            "promises": sorted(promises),
            "unveil": unveil_raw,
            "flag": load_flag("flag2.txt", "POLYCTF{openbsd-l2-pledge-unveil}", flag_dir),
        }
    return HTTPStatus.FORBIDDEN, {"ok": False, "error": "policy_check_failed"}


def check_doas(user: str, mode: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    if mode != "0600":
        return HTTPStatus.FORBIDDEN, {"ok": False, "error": "insecure_doas_conf_mode"}
    for rule in DOAS_RULES:
        if rule["user"] == user and rule["args"] == "":
            return HTTPStatus.OK, {
                "ok": True,
                "finding": "unrestricted_args",
                "rule": rule,
                "flag": load_flag("flag3.txt", "POLYCTF{openbsd-l3-doas-audit}", flag_dir),
            }
    return HTTPStatus.FORBIDDEN, {"ok": False, "error": "no_broad_rule_found"}


def verify_hardcore(chroot: str, pledge: str, doas_mode: str, pf_default: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    checks = {
        "chroot": chroot == "/var/www",
        "pledge": pledge == "stdio,rpath",
        "doas_mode": doas_mode == "0600",
        "pf_default": pf_default == "block",
    }
    if all(checks.values()):
        return HTTPStatus.OK, {
            "ok": True,
            "checks": checks,
            "flag": load_flag("flag4.txt", "POLYCTF{openbsd-l4-hardcore-posture}", flag_dir),
        }
    return HTTPStatus.FORBIDDEN, {"ok": False, "checks": checks}


def create_server(port: int = DEFAULT_PORT, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP server for OpenBSD security auditing labs."""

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
                        "track": "openbsd-pledge",
                        "codename": "Pledge & Iron",
                        "endpoints": [
                            "/api/httpd/fetch",
                            "/api/pledge/eval",
                            "/api/doas/check",
                            "/api/hardcore/verify",
                        ],
                    },
                )
                return

            qs = parse_qs(parsed.query)
            if parsed.path == "/api/httpd/fetch":
                relay_hdr = (self.headers.get("X-Relay-Profile") or qs.get("relay", [""])[0]).strip()
                code, body = httpd_fetch(qs.get("path", [""])[0].strip(), relay_hdr, flag_dir)
                self._send_json(code, body)
                return
            if parsed.path == "/api/pledge/eval":
                code, body = eval_pledge(
                    qs.get("promises", [""])[0],
                    qs.get("unveil", [""])[0].strip(),
                    qs.get("syscall", [""])[0].strip(),
                    qs.get("path", [""])[0].strip(),
                    flag_dir,
                )
                self._send_json(code, body)
                return
            if parsed.path == "/api/doas/check":
                code, body = check_doas(
                    qs.get("user", [""])[0].strip(),
                    qs.get("mode", [""])[0].strip(),
                    flag_dir,
                )
                self._send_json(code, body)
                return
            if parsed.path == "/api/hardcore/verify":
                code, body = verify_hardcore(
                    qs.get("chroot", [""])[0].strip(),
                    qs.get("pledge", [""])[0].strip(),
                    qs.get("doas_mode", [""])[0].strip(),
                    qs.get("pf_default", [""])[0].strip(),
                    flag_dir,
                )
                self._send_json(code, body)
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
