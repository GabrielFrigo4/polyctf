"""Runnable loopback lab for PolyCTF track omnios-zones (Sunlit Zones)."""

from __future__ import annotations

import json
import os
import xml.etree.ElementTree as ET
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DEFAULT_PORT = 8304
DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")

SMF_MANIFEST_XML = """<service_bundle type="manifest" name="site-sunlit">
  <service name="site/sunlit" type="service" version="1">
    <property_group name="startd" type="framework">
      <propval name="duration" type="astring" value="contract" />
    </property_group>
    <property_group name="config" type="application">
      <propval name="bind_addr" type="astring" value="127.0.0.1" />
      <propval name="secret_token" type="astring" value="__FLAG1__" />
    </property_group>
  </service>
</service_bundle>"""

RBAC_USERS: dict[str, dict[str, object]] = {
    "viewer": {"profiles": ["Basic Solaris User"], "privs": ["basic"]},
    "analyst": {"profiles": ["Basic Solaris User", "Zone Management"], "privs": ["basic", "proc_zone", "sys_config"]},
}

ZONE_CONFIGS: dict[str, dict[str, object]] = {
    "sunlit-app": {
        "ip_type": "exclusive",
        "limitpriv": "default,proc_zone",
        "lofs_mounts": [{"source": "/var/lib/polyctf", "dir": "/zone/secrets", "ro": False}],
    },
    "sunlit-strict": {
        "ip_type": "exclusive",
        "limitpriv": "default",
        "lofs_mounts": [],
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


def query_smf(fmri: str, prop: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    if fmri != "svc:/site/sunlit:default":
        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "fmri_not_found"}
    root = ET.fromstring(SMF_MANIFEST_XML)
    props: dict[str, str] = {}
    for pg in root.findall(".//property_group"):
        pg_name = pg.attrib.get("name", "")
        for pv in pg.findall("propval"):
            key = f"{pg_name}/{pv.attrib.get('name', '')}"
            props[key] = pv.attrib.get("value", "")
    if prop not in props:
        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "property_not_found", "available": sorted(props.keys())}
    val = props[prop]
    if val == "__FLAG1__":
        val = load_flag("flag1.txt", "POLYCTF{omnios-l1-smf-prop}", flag_dir)
    return HTTPStatus.OK, {"ok": True, "fmri": fmri, "property": prop, "value": val}


def check_rbac(user: str, action: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    info = RBAC_USERS.get(user)
    if info is None:
        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "user_not_found"}
    privs = info["privs"]
    assert isinstance(privs, list)
    if action == "audit-excess" and ("proc_zone" in privs or "sys_config" in privs):
        return HTTPStatus.OK, {
            "ok": True,
            "user": user,
            "profiles": info["profiles"],
            "excess_privs": [p for p in privs if p != "basic"],
            "flag": load_flag("flag2.txt", "POLYCTF{omnios-l2-rbac-priv}", flag_dir),
        }
    return HTTPStatus.FORBIDDEN, {"ok": False, "user": user, "error": "no_excess_privilege_found"}


def inspect_zone(zone: str, check: str, flag_dir: Path | None) -> tuple[int, dict[str, object]]:
    cfg = ZONE_CONFIGS.get(zone)
    if cfg is None:
        return HTTPStatus.NOT_FOUND, {"ok": False, "error": "zone_not_found"}
    mounts = cfg["lofs_mounts"]
    assert isinstance(mounts, list)
    if check == "lofs" and any(not m.get("ro", True) for m in mounts):
        return HTTPStatus.OK, {
            "ok": True,
            "zone": zone,
            "finding": "rw_lofs_mount",
            "mounts": mounts,
            "flag": load_flag("flag3.txt", "POLYCTF{omnios-l3-zone-lofs}", flag_dir),
        }
    return HTTPStatus.FORBIDDEN, {"ok": False, "zone": zone, "error": "no_zone_finding_matched"}


def create_server(port: int = DEFAULT_PORT, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP server for OmniOS SMF/RBAC/Zones labs."""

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
                        "track": "omnios-zones",
                        "codename": "Sunlit Zones",
                        "endpoints": ["/api/smf/manifest", "/api/rbac/check", "/api/zone/config"],
                    },
                )
                return

            qs = parse_qs(parsed.query)
            if parsed.path == "/api/smf/manifest":
                code, body = query_smf(
                    qs.get("fmri", [""])[0].strip(),
                    qs.get("prop", [""])[0].strip(),
                    flag_dir,
                )
                self._send_json(code, body)
                return
            if parsed.path == "/api/rbac/check":
                code, body = check_rbac(
                    qs.get("user", [""])[0].strip(),
                    qs.get("action", [""])[0].strip(),
                    flag_dir,
                )
                self._send_json(code, body)
                return
            if parsed.path == "/api/zone/config":
                code, body = inspect_zone(
                    qs.get("zone", [""])[0].strip(),
                    qs.get("check", [""])[0].strip(),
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
