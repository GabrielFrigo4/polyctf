"""Runnable loopback lab for PolyCTF track alpine-musl (Minimalist Edge)."""

from __future__ import annotations

import json
import os
import posixpath
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DEFAULT_PORT = 8307
DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")

OPENRC_FILES = {
    "/etc/conf.d/svcapp": "command_user=\"svcapp:svcapp\"\npidfile=\"/run/svcapp.pid\"\n",
    "/etc/conf.d/nginx": "command_user=\"nginx:nginx\"\npidfile=\"/run/nginx.pid\"\n",
}

GNU_ONLY_FLAGS = frozenset({"--preserve-environment", "--login", "--shell", "-E"})


def load_flag(flag_file: str, default_value: str, flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    candidate = base / flag_file
    if candidate.is_file():
        text = candidate.read_text(encoding="utf-8").strip()
        if text:
            return text
    return default_value


def resolve_openrc_conf(service: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    """Simulate a single-pass traversal filter on /etc/conf.d/<service>."""
    if not service:
        return HTTPStatus.BAD_REQUEST, {"ok": False, "error": "missing_service"}
    sanitized = service.replace("../", "")
    normalized = posixpath.normpath(posixpath.join("/etc/conf.d", sanitized))
    if normalized in OPENRC_FILES:
        return HTTPStatus.OK, {"ok": True, "path": normalized, "content": OPENRC_FILES[normalized]}
    if normalized == "/var/lib/polyctf/flag1.txt":
        return HTTPStatus.OK, {
            "ok": True,
            "path": normalized,
            "flag": load_flag("flag1.txt", "POLYCTF{alpine-musl-l1-openrc-traversal}", flag_dir),
        }
    return HTTPStatus.FORBIDDEN, {"ok": False, "error": "conf_not_accessible", "resolved": normalized}


def evaluate_su_exec(wrapper: str, user: str, flags_raw: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    """Evaluate BusyBox ash / su-exec privilege-drop policy."""
    tokens = [tok for tok in flags_raw.split() if tok]
    if wrapper != "su-exec":
        return HTTPStatus.FORBIDDEN, {"ok": False, "error": "unsafe_wrapper", "wrapper": wrapper}
    if user in ("", "root", "0"):
        return HTTPStatus.FORBIDDEN, {"ok": False, "error": "must_drop_to_non_root"}
    if any(tok in GNU_ONLY_FLAGS for tok in tokens):
        return HTTPStatus.FORBIDDEN, {"ok": False, "error": "non_posix_flag_detected"}
    return HTTPStatus.OK, {
        "ok": True,
        "wrapper": wrapper,
        "user": user,
        "flag": load_flag("flag2.txt", "POLYCTF{alpine-musl-l2-su-exec-drop}", flag_dir),
    }


def check_mallocng_size(count_raw: str, size_raw: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    """Simulate a 32-bit unsigned multiplication wrap before bounds checking."""
    try:
        count = int(count_raw)
        elem_size = int(size_raw)
    except ValueError:
        return HTTPStatus.BAD_REQUEST, {"ok": False, "error": "invalid_integer"}
    if count <= 0 or elem_size <= 0:
        return HTTPStatus.BAD_REQUEST, {"ok": False, "error": "non_positive_dimension"}

    exact_total = count * elem_size
    wrapped_32 = exact_total & 0xFFFFFFFF
    if wrapped_32 < 4096 and exact_total >= (1 << 32):
        return HTTPStatus.OK, {
            "ok": True,
            "overflow_detected": True,
            "exact_bytes": exact_total,
            "wrapped_bytes": wrapped_32,
            "flag": load_flag("flag3.txt", "POLYCTF{alpine-musl-l3-mallocng-wrap}", flag_dir),
        }
    return HTTPStatus.FORBIDDEN, {
        "ok": False,
        "overflow_detected": False,
        "exact_bytes": exact_total,
        "wrapped_bytes": wrapped_32,
    }


def create_server(port: int = DEFAULT_PORT, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP server for Alpine musl/OpenRC/BusyBox labs."""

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
                        "track": "alpine-musl",
                        "codename": "Minimalist Edge",
                        "endpoints": ["/api/openrc/conf", "/api/ash/exec", "/api/musl/check"],
                    },
                )
                return

            qs = parse_qs(parsed.query)
            if parsed.path == "/api/openrc/conf":
                code, body = resolve_openrc_conf(qs.get("service", [""])[0], flag_dir)
                self._send_json(code, body)
                return
            if parsed.path == "/api/ash/exec":
                code, body = evaluate_su_exec(
                    qs.get("wrapper", [""])[0].strip(),
                    qs.get("user", [""])[0].strip(),
                    qs.get("flags", [""])[0],
                    flag_dir,
                )
                self._send_json(code, body)
                return
            if parsed.path == "/api/musl/check":
                code, body = check_mallocng_size(
                    qs.get("count", [""])[0].strip(),
                    qs.get("size", [""])[0].strip(),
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
