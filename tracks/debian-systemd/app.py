"""Runnable loopback lab for PolyCTF track debian-systemd (Unit Hardening)."""

from __future__ import annotations

import fnmatch
import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DEFAULT_PORT = 8306
DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")

SYSTEMD_UNITS: dict[str, dict[str, str]] = {
    "backup.service": {
        "User": "backup",
        "ProtectSystem": "strict",
        "PrivateTmp": "yes",
        "NoNewPrivileges": "yes",
        "ExecStart": "/usr/local/bin/backup-job",
    },
    "backup.service.d/override.conf": {
        "User": "root",
        "ProtectSystem": "no",
        "PrivateTmp": "no",
        "NoNewPrivileges": "no",
        "Environment": "BACKUP_TOKEN=<flag1>",
    },
}

APPARMOR_PROFILES: dict[str, dict[str, object]] = {
    "webapp": {
        "mode": "complain",
        "rules": ["/var/www/**", "/etc/webapp/**", "/var/lib/polyctf/flag2.txt"],
    },
    "webapp-strict": {
        "mode": "enforce",
        "rules": ["/var/www/public/**"],
    },
}

CAPABILITY_BITS: dict[str, int] = {
    "CAP_NET_BIND_SERVICE": 1 << 10,
    "CAP_CHOWN": 1 << 0,
    "CAP_DAC_OVERRIDE": 1 << 1,
    "CAP_DAC_READ_SEARCH": 1 << 2,
    "CAP_SYS_ADMIN": 1 << 21,
}


def load_flag(flag_file: str, default_value: str, flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    candidate = base / flag_file
    if candidate.is_file():
        text = candidate.read_text(encoding="utf-8").strip()
        if text:
            return text
    return default_value


def inspect_systemd_unit(name: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    unit = SYSTEMD_UNITS.get(name)
    if unit is None:
        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "unit_not_found"}
    rendered = dict(unit)
    issues: list[str] = []
    if rendered.get("NoNewPrivileges") != "yes":
        issues.append("missing_NoNewPrivileges")
    if rendered.get("ProtectSystem") != "strict":
        issues.append("weak_ProtectSystem")
    if rendered.get("PrivateTmp") != "yes":
        issues.append("missing_PrivateTmp")
    if rendered.get("Environment") == "BACKUP_TOKEN=<flag1>":
        rendered["Environment"] = f"BACKUP_TOKEN={load_flag('flag1.txt', 'POLYCTF{debian-l1-unit-override}', flag_dir)}"
    return HTTPStatus.OK, {"ok": True, "unit": name, "directives": rendered, "issues": issues}


def check_apparmor(profile_name: str, req_path: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    profile = APPARMOR_PROFILES.get(profile_name)
    if profile is None:
        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "profile_not_found"}
    rules = profile["rules"]
    assert isinstance(rules, list)
    allowed = any(fnmatch.fnmatch(req_path, pattern) for pattern in rules)
    if not allowed:
        return HTTPStatus.FORBIDDEN, {"ok": False, "error": "apparmor_denied", "mode": profile["mode"]}
    payload: dict[str, object] = {"ok": True, "profile": profile_name, "mode": profile["mode"], "path": req_path}
    if req_path == "/var/lib/polyctf/flag2.txt":
        payload["flag"] = load_flag("flag2.txt", "POLYCTF{debian-l2-apparmor-complain}", flag_dir)
    return HTTPStatus.OK, payload


def audit_capabilities(caps_raw: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    requested = [c.strip().upper() for c in caps_raw.split(",") if c.strip()]
    if not requested:
        return HTTPStatus.BAD_REQUEST, {"ok": False, "error": "missing_caps"}
    unknown = [c for c in requested if c not in CAPABILITY_BITS]
    if unknown:
        return HTTPStatus.BAD_REQUEST, {"ok": False, "error": "unknown_capability", "unknown": unknown}
    mask = 0
    for cap in requested:
        mask |= CAPABILITY_BITS[cap]
    if set(requested) == {"CAP_NET_BIND_SERVICE"}:
        return HTTPStatus.OK, {
            "ok": True,
            "minimal": True,
            "mask": hex(mask),
            "flag": load_flag("flag3.txt", "POLYCTF{debian-l3-caps-minimal}", flag_dir),
        }
    return HTTPStatus.FORBIDDEN, {
        "ok": False,
        "minimal": False,
        "mask": hex(mask),
        "error": "excessive_or_wrong_capabilities",
    }


def create_server(port: int = DEFAULT_PORT, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP server for Debian systemd/AppArmor/caps labs."""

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
                        "track": "debian-systemd",
                        "codename": "Unit Hardening",
                        "endpoints": ["/api/systemd/unit", "/api/apparmor/check", "/api/caps/audit"],
                    },
                )
                return

            qs = parse_qs(parsed.query)
            if parsed.path == "/api/systemd/unit":
                code, body = inspect_systemd_unit(qs.get("name", [""])[0].strip(), flag_dir)
                self._send_json(code, body)
                return
            if parsed.path == "/api/apparmor/check":
                code, body = check_apparmor(
                    qs.get("profile", [""])[0].strip(),
                    qs.get("path", [""])[0].strip(),
                    flag_dir,
                )
                self._send_json(code, body)
                return
            if parsed.path == "/api/caps/audit":
                code, body = audit_capabilities(qs.get("caps", [""])[0], flag_dir)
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
