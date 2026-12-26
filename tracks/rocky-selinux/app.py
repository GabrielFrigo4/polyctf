"""Runnable loopback lab for PolyCTF track rocky-selinux (Labelled Cage)."""

from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DEFAULT_PORT = 8305
DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")

FIREWALLD_ZONES: dict[str, dict[str, object]] = {
    "public": {"services": ["ssh", "https"], "rich_rules": []},
    "internal": {
        "services": ["ssh"],
        "rich_rules": ['rule family="ipv4" source address="10.0.0.0/8" port port="8305" protocol="tcp" accept'],
    },
}


def load_flag(flag_file: str, default_value: str, flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    candidate = base / flag_file
    if candidate.is_file():
        text = candidate.read_text(encoding="utf-8").strip()
        if text:
            return text
    return default_value


def check_selinux(src: str, dst: str, boolean: str, mode: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    if mode not in ("enforcing", "permissive"):
        return HTTPStatus.BAD_REQUEST, {"ok": False, "error": "invalid_selinux_mode"}
    if src == "httpd_t" and dst == "var_lib_t" and boolean == "httpd_read_user_content" and mode == "enforcing":
        return HTTPStatus.OK, {
            "ok": True,
            "avc_diagnosis": "matched_boolean",
            "context": f"{src} -> {dst}",
            "flag": load_flag("flag1.txt", "POLYCTF{rocky-l1-selinux-avc}", flag_dir),
        }
    return HTTPStatus.FORBIDDEN, {"ok": False, "error": "avc_denied", "mode": mode}


def inspect_firewalld(zone: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    cfg = FIREWALLD_ZONES.get(zone)
    if cfg is None:
        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "zone_not_found"}
    rich_rules = cfg["rich_rules"]
    assert isinstance(rich_rules, list)
    if rich_rules:
        return HTTPStatus.OK, {
            "ok": True,
            "zone": zone,
            "rich_rules": rich_rules,
            "flag": load_flag("flag2.txt", "POLYCTF{rocky-l2-firewalld-rich}", flag_dir),
        }
    return HTTPStatus.OK, {"ok": True, "zone": zone, "services": cfg["services"], "rich_rules": []}


def check_podman_subuid(subuid_start_raw: str, container_uid_raw: str, label: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    try:
        subuid_start = int(subuid_start_raw)
        container_uid = int(container_uid_raw)
    except ValueError:
        return HTTPStatus.BAD_REQUEST, {"ok": False, "error": "invalid_uid"}
    if subuid_start < 100000 or container_uid < 1:
        return HTTPStatus.FORBIDDEN, {"ok": False, "error": "invalid_rootless_range"}
    host_uid = subuid_start + container_uid - 1
    if label != ":Z":
        return HTTPStatus.FORBIDDEN, {"ok": False, "error": "selinux_private_label_required"}
    return HTTPStatus.OK, {
        "ok": True,
        "host_uid": host_uid,
        "label": label,
        "flag": load_flag("flag3.txt", "POLYCTF{rocky-l3-podman-subuid}", flag_dir),
    }


def create_server(port: int = DEFAULT_PORT, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP server for Rocky Linux SELinux/firewalld/Podman labs."""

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
                        "track": "rocky-selinux",
                        "codename": "Labelled Cage",
                        "endpoints": ["/api/selinux/check", "/api/firewalld/zone", "/api/podman/subuid"],
                    },
                )
                return

            qs = parse_qs(parsed.query)
            if parsed.path == "/api/selinux/check":
                code, body = check_selinux(
                    qs.get("src", [""])[0].strip(),
                    qs.get("dst", [""])[0].strip(),
                    qs.get("bool", [""])[0].strip(),
                    qs.get("mode", [""])[0].strip().lower(),
                    flag_dir,
                )
                self._send_json(code, body)
                return
            if parsed.path == "/api/firewalld/zone":
                code, body = inspect_firewalld(qs.get("zone", [""])[0].strip(), flag_dir)
                self._send_json(code, body)
                return
            if parsed.path == "/api/podman/subuid":
                code, body = check_podman_subuid(
                    qs.get("start", [""])[0].strip(),
                    qs.get("uid", [""])[0].strip(),
                    qs.get("label", [""])[0].strip(),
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
