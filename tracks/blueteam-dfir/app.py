"""Runnable Python DFIR triage service for PolyCTF track blueteam-dfir (Silent Trace)."""

from __future__ import annotations

import json
import os
import re
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

DEFAULT_PORT = 8201
DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")
TRACK_DIR = Path(__file__).resolve().parent
LEAKS_DIR = TRACK_DIR / "leaks"


def load_flag(flag_file: str, default_value: str, flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    candidate = base / flag_file
    if candidate.is_file():
        text = candidate.read_text(encoding="utf-8").strip()
        if text:
            return text
    return default_value


def parse_auth_log() -> dict[str, str]:
    text = (LEAKS_DIR / "auth.log").read_text(encoding="utf-8")
    for line in text.splitlines():
        if "Accepted publickey" in line and "svc-audit" in line:
            ts_match = re.match(r"^(\S+)", line)
            return {
                "timestamp": ts_match.group(1) if ts_match else "",
                "user": "svc-audit",
            }
    return {"timestamp": "", "user": ""}


def parse_anomalous_unit() -> dict[str, str]:
    units = json.loads((LEAKS_DIR / "systemd_units.json").read_text(encoding="utf-8"))
    for entry in units:
        if not entry.get("baseline", True):
            return {"unit": entry["unit"], "user": entry["user"]}
    return {"unit": "", "user": ""}


def parse_pflog_anomaly() -> dict[str, str]:
    text = (LEAKS_DIR / "pflog.txt").read_text(encoding="utf-8")
    for line in text.splitlines():
        if "BLOCK" in line:
            port_match = re.search(r"dpt=(\d+)", line)
            return {"action": "BLOCK", "dport": port_match.group(1) if port_match else ""}
    return {"action": "", "dport": ""}


def parse_yara_rule_name() -> str:
    text = (LEAKS_DIR / "yara_rule.yar").read_text(encoding="utf-8")
    match = re.search(r"^\s*rule\s+([A-Za-z0-9_]+)", text, re.MULTILINE)
    return match.group(1) if match else ""


def create_server(port: int = DEFAULT_PORT, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only forensic triage HTTP server for track blueteam-dfir."""
    auth_ev = parse_auth_log()
    unit_ev = parse_anomalous_unit()
    pf_ev = parse_pflog_anomaly()
    rule_name = parse_yara_rule_name()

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

        def _read_json(self) -> dict[str, object] | None:
            length = int(self.headers.get("Content-Length") or "0")
            if length <= 0 or length > 65536:
                return None
            try:
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                return data if isinstance(data, dict) else None
            except (UnicodeDecodeError, json.JSONDecodeError):
                return None

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path in ("/", "/health"):
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "track": "blueteam-dfir",
                        "codename": "Silent Trace",
                        "stack": "python-dfir",
                        "artifacts": sorted(p.name for p in LEAKS_DIR.glob("*") if p.is_file()),
                    },
                )
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not_found"})

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            body = self._read_json()
            if body is None:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "invalid_json"})
                return

            if parsed.path == "/api/l1/timeline":
                if (
                    str(body.get("timestamp", "")).strip() == auth_ev["timestamp"]
                    and str(body.get("user", "")).strip() == auth_ev["user"]
                ):
                    flag_val = load_flag("flag1.txt", "POLYCTF{dfir-l1-default}", flag_dir)
                    self._send_json(HTTPStatus.OK, {"ok": True, "level": "flag1.txt", "flag": flag_val})
                    return
                self._send_json(HTTPStatus.FORBIDDEN, {"ok": False, "error": "timeline_mismatch"})
                return

            if parsed.path == "/api/l2/persistence":
                if (
                    str(body.get("unit", "")).strip() == unit_ev["unit"]
                    and str(body.get("user", "")).strip() == unit_ev["user"]
                ):
                    flag_val = load_flag("flag2.txt", "POLYCTF{dfir-l2-default}", flag_dir)
                    self._send_json(HTTPStatus.OK, {"ok": True, "level": "flag2.txt", "flag": flag_val})
                    return
                self._send_json(HTTPStatus.FORBIDDEN, {"ok": False, "error": "unit_mismatch"})
                return

            if parsed.path == "/api/l3/firewall":
                if (
                    str(body.get("action", "")).strip().upper() == pf_ev["action"]
                    and str(body.get("dport", "")).strip() == pf_ev["dport"]
                ):
                    flag_val = load_flag("flag3.txt", "POLYCTF{dfir-l3-default}", flag_dir)
                    self._send_json(HTTPStatus.OK, {"ok": True, "level": "flag3.txt", "flag": flag_val})
                    return
                self._send_json(HTTPStatus.FORBIDDEN, {"ok": False, "error": "firewall_mismatch"})
                return

            if parsed.path == "/api/l4/report":
                if (
                    str(body.get("rule", "")).strip() == rule_name
                    and body.get("logs_immutable") is True
                ):
                    flag_val = load_flag("flag4.txt", "POLYCTF{dfir-l4-default}", flag_dir)
                    self._send_json(HTTPStatus.OK, {"ok": True, "level": "flag4.txt", "flag": flag_val})
                    return
                self._send_json(HTTPStatus.FORBIDDEN, {"ok": False, "error": "report_incomplete"})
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
