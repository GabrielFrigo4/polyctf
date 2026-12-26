"""Runnable loopback lab for PolyCTF track netbsd-pax (Portable Shield)."""

from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DEFAULT_PORT = 8303
DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")

VERIEXEC_SIGNATURES: dict[str, dict[str, str]] = {
    "/usr/local/bin/sensor": {
        "expected": "a1b2c3d4e5f60718",
        "observed": "a1b2c3d4e5f60718",
        "strict": "2",
    },
    "/usr/local/bin/helper": {
        "expected": "deadbeef11223344",
        "observed": "cafebabe99887766",
        "strict": "2",
    },
}

NPF_GROUPS: dict[str, dict[str, object]] = {
    "external": {"allow_ports": [443], "rump_isolated": False},
    "rump-audit": {"allow_ports": [8303], "rump_isolated": True},
}


def load_flag(flag_file: str, default_value: str, flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    candidate = base / flag_file
    if candidate.is_file():
        text = candidate.read_text(encoding="utf-8").strip()
        if text:
            return text
    return default_value


def eval_pax(flags_raw: str, op: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    cleaned = flags_raw.replace(" ", "")
    mprotect_on = "+M" in cleaned and "-M" not in cleaned
    aslr_on = "+A" in cleaned and "-A" not in cleaned
    segv_on = "+G" in cleaned and "-G" not in cleaned
    if op == "rwx" and mprotect_on:
        return HTTPStatus.FORBIDDEN, {"ok": False, "error": "pax_mprotect_blocked_rwx"}
    if mprotect_on and aslr_on and segv_on and op == "rx":
        return HTTPStatus.OK, {
            "ok": True,
            "pax": {"mprotect": True, "aslr": True, "segvguard": True},
            "flag": load_flag("flag1.txt", "POLYCTF{netbsd-l1-pax-hardened}", flag_dir),
        }
    return HTTPStatus.FORBIDDEN, {
        "ok": False,
        "error": "pax_policy_incomplete",
        "pax": {"mprotect": mprotect_on, "aslr": aslr_on, "segvguard": segv_on},
    }


def check_veriexec(binary: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    entry = VERIEXEC_SIGNATURES.get(binary)
    if entry is None:
        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "not_in_veriexec_db"}
    tampered = entry["expected"] != entry["observed"]
    if tampered:
        return HTTPStatus.OK, {
            "ok": True,
            "binary": binary,
            "tampered": True,
            "expected": entry["expected"],
            "observed": entry["observed"],
            "flag": load_flag("flag2.txt", "POLYCTF{netbsd-l2-veriexec-mismatch}", flag_dir),
        }
    return HTTPStatus.OK, {"ok": True, "binary": binary, "tampered": False, "digest": entry["expected"]}


def validate_npf(group: str, port_raw: str, mode: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    cfg = NPF_GROUPS.get(group)
    if cfg is None:
        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "group_not_found"}
    try:
        port = int(port_raw)
    except ValueError:
        return HTTPStatus.BAD_REQUEST, {"ok": False, "error": "invalid_port"}
    allowed_ports = cfg["allow_ports"]
    assert isinstance(allowed_ports, list)
    if port not in allowed_ports:
        return HTTPStatus.FORBIDDEN, {"ok": False, "error": "npf_blocked_port"}
    if cfg["rump_isolated"] and mode == "rump":
        return HTTPStatus.OK, {
            "ok": True,
            "group": group,
            "port": port,
            "rump_isolated": True,
            "flag": load_flag("flag3.txt", "POLYCTF{netbsd-l3-npf-rump}", flag_dir),
        }
    return HTTPStatus.FORBIDDEN, {"ok": False, "error": "not_rump_isolated"}


def create_server(port: int = DEFAULT_PORT, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP server for NetBSD PaX/Veriexec/npf labs."""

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
                        "track": "netbsd-pax",
                        "codename": "Portable Shield",
                        "endpoints": ["/api/pax/eval", "/api/veriexec/check", "/api/npf/validate"],
                    },
                )
                return

            qs = parse_qs(parsed.query)
            if parsed.path == "/api/pax/eval":
                code, body = eval_pax(qs.get("flags", [""])[0], qs.get("op", [""])[0].strip().lower(), flag_dir)
                self._send_json(code, body)
                return
            if parsed.path == "/api/veriexec/check":
                code, body = check_veriexec(qs.get("binary", [""])[0].strip(), flag_dir)
                self._send_json(code, body)
                return
            if parsed.path == "/api/npf/validate":
                code, body = validate_npf(
                    qs.get("group", [""])[0].strip(),
                    qs.get("port", [""])[0].strip(),
                    qs.get("mode", [""])[0].strip().lower(),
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
