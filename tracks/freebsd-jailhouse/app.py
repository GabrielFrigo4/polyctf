"""Runnable loopback lab for PolyCTF track freebsd-jailhouse (Jailhouse ZFS)."""

from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DEFAULT_PORT = 8301
DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")

JAIL_CONFIGS: dict[str, dict[str, str]] = {
    "edgeweb": {
        "exec.clean": "true",
        "allow.mount.devfs": "true",
        "allow.raw_sockets": "false",
        "enforce_statfs": "0",
        "devfs_ruleset": "4",
    },
    "strictweb": {
        "exec.clean": "true",
        "allow.mount.devfs": "false",
        "allow.raw_sockets": "false",
        "enforce_statfs": "2",
        "devfs_ruleset": "5",
    },
}

ZFS_SNAPSHOTS: dict[str, dict[str, str]] = {
    "zroot/jails/edgeweb": {
        "head": "service_config=redacted",
        "pre-rotate": "service_token=<flag2>",
    },
}

PF_RULES: list[dict[str, object]] = [
    {"action": "block", "quick": False, "proto": "tcp", "port": 0, "rule": "block log all"},
    {"action": "pass", "quick": True, "proto": "tcp", "port": 443, "rule": "pass in quick proto tcp to port 443 keep state"},
    {"action": "block", "quick": True, "proto": "tcp", "port": 22, "rule": "block in quick proto tcp to port 22"},
]


def load_flag(flag_file: str, default_value: str, flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    candidate = base / flag_file
    if candidate.is_file():
        text = candidate.read_text(encoding="utf-8").strip()
        if text:
            return text
    return default_value


def inspect_jail(name: str, param: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    cfg = JAIL_CONFIGS.get(name)
    if cfg is None:
        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "jail_not_found"}
    findings = [
        k for k, v in cfg.items()
        if (k == "allow.mount.devfs" and v == "true") or (k == "enforce_statfs" and v == "0")
    ]
    if param and param in findings:
        return HTTPStatus.OK, {
            "ok": True,
            "jail": name,
            "finding": param,
            "value": cfg[param],
            "flag": load_flag("flag1.txt", "POLYCTF{freebsd-l1-jail-allow}", flag_dir),
        }
    return HTTPStatus.FORBIDDEN, {"ok": False, "jail": name, "error": "no_weak_param_matched", "params": sorted(cfg.keys())}


def read_zfs_snapshot(dataset: str, snap: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    ds = ZFS_SNAPSHOTS.get(dataset)
    if ds is None or snap not in ds:
        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "snapshot_not_found"}
    val = ds[snap]
    if val == "service_token=<flag2>":
        return HTTPStatus.OK, {
            "ok": True,
            "snapshot": f"{dataset}@{snap}",
            "content": val.replace("<flag2>", load_flag("flag2.txt", "POLYCTF{freebsd-l2-zfs-snap}", flag_dir)),
        }
    return HTTPStatus.OK, {"ok": True, "snapshot": f"{dataset}@{snap}", "content": val}


def capsicum_open(mode: str, rights_raw: str, target: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    rights = {r.strip().upper() for r in rights_raw.split(",") if r.strip()}
    if mode != "openat":
        return HTTPStatus.FORBIDDEN, {"ok": False, "error": "cap_mode_violation_use_openat"}
    if ".." in target or target.startswith("/"):
        return HTTPStatus.FORBIDDEN, {"ok": False, "error": "ecapmode_path_escape"}
    if target != "flag3.txt":
        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "file_not_found"}
    if rights == {"CAP_READ", "CAP_LOOKUP"}:
        return HTTPStatus.OK, {
            "ok": True,
            "dirfd_rights": sorted(rights),
            "flag": load_flag("flag3.txt", "POLYCTF{freebsd-l3-capsicum}", flag_dir),
        }
    return HTTPStatus.FORBIDDEN, {"ok": False, "error": "cap_rights_mismatch"}


def evaluate_pf(proto: str, port_raw: str, policy: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    try:
        port = int(port_raw)
    except ValueError:
        return HTTPStatus.BAD_REQUEST, {"ok": False, "error": "invalid_port"}
    matched = PF_RULES[0]
    for rule in PF_RULES:
        if rule["proto"] == proto and (rule["port"] == 0 or rule["port"] == port):
            matched = rule
            if rule["quick"]:
                break
    if matched["action"] == "pass" and port == 443 and policy == "default-deny":
        return HTTPStatus.OK, {
            "ok": True,
            "matched_rule": matched["rule"],
            "flag": load_flag("flag4.txt", "POLYCTF{freebsd-l4-pf-hardened}", flag_dir),
        }
    return HTTPStatus.FORBIDDEN, {"ok": False, "matched_rule": matched["rule"], "action": matched["action"]}


def create_server(port: int = DEFAULT_PORT, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP server for FreeBSD Jail/ZFS/Capsicum/pf labs."""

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
                        "track": "freebsd-jailhouse",
                        "codename": "Jailhouse ZFS",
                        "endpoints": [
                            "/api/jail/inspect",
                            "/api/zfs/read",
                            "/api/capsicum/open",
                            "/api/pf/audit",
                        ],
                    },
                )
                return

            qs = parse_qs(parsed.query)
            if parsed.path == "/api/jail/inspect":
                code, body = inspect_jail(
                    qs.get("jail", [""])[0].strip(),
                    qs.get("param", [""])[0].strip(),
                    flag_dir,
                )
                self._send_json(code, body)
                return
            if parsed.path == "/api/zfs/read":
                code, body = read_zfs_snapshot(
                    qs.get("dataset", [""])[0].strip(),
                    qs.get("snap", [""])[0].strip(),
                    flag_dir,
                )
                self._send_json(code, body)
                return
            if parsed.path == "/api/capsicum/open":
                code, body = capsicum_open(
                    qs.get("mode", [""])[0].strip(),
                    qs.get("rights", [""])[0],
                    qs.get("target", [""])[0].strip(),
                    flag_dir,
                )
                self._send_json(code, body)
                return
            if parsed.path == "/api/pf/audit":
                code, body = evaluate_pf(
                    qs.get("proto", ["tcp"])[0].strip().lower(),
                    qs.get("port", [""])[0].strip(),
                    qs.get("policy", [""])[0].strip().lower(),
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
