"""Hardened loopback-only HTTP server and JSON API for PolyCTF Web UI."""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import tempfile
import threading
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from polyctf import __version__
from polyctf.core import hq_operator
from polyctf.core.catalog import (
    CONTENT_CLASSES,
    DIFFICULTY_LABELS,
    INFRA_TAXONOMY,
    OS_ROLE_CATALOG,
    RUNTIME_TAXONOMY,
)
from polyctf.core.engine import PolyCTFEngine
from polyctf.core.importer import MAX_FILES, MAX_UNPACKED_BYTES, import_declarative_package
from polyctf.core.lifecycle import apply_self_update, check_for_updates
from polyctf.core.tracks import read_track_intro
from polyctf.core.images import load_image_catalog
from polyctf.core.security import PolyCTFSecurityError, ensure_loopback_host, ensure_within, validate_port
from polyctf.web.daemon import clear_web_state, log_file_path, write_web_state

DEFAULT_WEB_PORT = 7331
STATIC_DIR = Path(__file__).resolve().parent / "static"
ARTICLES_DIR = Path(__file__).resolve().parent / "articles"
ACADEMY_ARTICLES = frozenset({"m0", "m1", "m2", "m3", "m4", "m5"})
STATIC_FILES = frozenset(
    {
        "index.html",
        "app.css",
        "screens.css",
        "academy.css",
        "md.css",
        "binder.css",
        "api_dom.js",
        "api.js",
        "os_icons.js",
        "ui_icons.js",
        "sfx.js",
        "ambient.js",
        "md_hl.js",
        "md_mermaid.js",
        "md_render.js",
        "store_progress.js",
        "store.js",
        "router.js",
        "attackbox.js",
        "glossary_data.js",
        "glossary_articles.js",
        "academy_data_core.js",
        "academy_data_m0.js",
        "academy_data_m1.js",
        "academy_data_m2.js",
        "academy_data_m3.js",
        "academy_data_m4_eco.js",
        "academy_data_m4.js",
        "academy_data_m5.js",
        "academy_svg.js",
        "academy_helpers.js",
        "academy.js",
        "prologue_vfs.js",
        "prologue_shell.js",
        "prologue_cmds_core.js",
        "prologue_cmds_sys.js",
        "prologue_data.js",
        "prologue_fsm.js",
        "prologue.js",
        "ui_menu.js",
        "ui_select_data.js",
        "ui_select.js",
        "ui_lobby.js",
        "ui_almanac_data.js",
        "ui_almanac_os_data.js",
        "ui_almanac_tabs.js",
        "ui_almanac.js",
        "ui_options_doctor.js",
        "ui_options_import.js",
        "ui_options.js",
        "ui_ops_dossier.js",
        "ui_ops_tabs.js",
        "ui_ops_intel.js",
        "ui_ops_hq.js",
        "ui_ops.js",
        "app.js",
    }
)
SAFE_OS_ID_RE = re.compile(r"^[a-z0-9_-]+$")
MAX_BODY_BYTES = 65536
MAX_UPLOAD_BODY_BYTES = 16 * 1024 * 1024
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
}
CSP_HEADER = (
    "default-src 'none'; script-src 'self'; style-src 'self'; "
    "img-src 'self' data:; connect-src 'self'; base-uri 'none'; "
    "form-action 'self'; frame-ancestors 'none'"
)


class PolyCTFHTTPServer(ThreadingHTTPServer):
    """ThreadingHTTPServer bound strictly to 127.0.0.1 holding a PolyCTFEngine."""

    allow_reuse_address = os.name != "nt"

    def __init__(self, port: int, engine: PolyCTFEngine, bind_host: str = "127.0.0.1") -> None:
        host = ensure_loopback_host(bind_host)
        clean_port = 0 if port == 0 else validate_port(port, "port")
        self.engine = engine
        self.shutdown_token = secrets.token_urlsafe(32)
        super().__init__((host, clean_port), PolyCTFHandler)

    @property
    def bound_port(self) -> int:
        """Return the active TCP port bound on 127.0.0.1."""
        return int(self.server_address[1])


class PolyCTFHandler(BaseHTTPRequestHandler):
    """Request handler enforcing Host allowlist, CSRF guard, CSP, and JSON API."""

    server: PolyCTFHTTPServer

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _allowed_hosts(self) -> set[str]:
        port = self.server.bound_port
        if port == 80:
            return {"127.0.0.1", "localhost", "127.0.0.1:80", "localhost:80"}
        return {f"127.0.0.1:{port}", f"localhost:{port}"}

    def _check_host(self) -> bool:
        host = (self.headers.get("Host") or "").strip().lower()
        if host not in self._allowed_hosts():
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Invalid Host header"})
            return False
        return True

    def _check_csrf(self) -> bool:
        if self.headers.get("X-PolyCTF-Request") != "1":
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Missing X-PolyCTF-Request header"})
            return False
        fetch_site = (self.headers.get("Sec-Fetch-Site") or "").strip().lower()
        if fetch_site and fetch_site not in ("same-origin", "none"):
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Forbidden Sec-Fetch-Site"})
            return False
        origin = self.headers.get("Origin")
        if origin:
            parsed = urlparse(origin)
            if parsed.scheme != "http" or parsed.netloc.lower() not in self._allowed_hosts():
                self._send_json(HTTPStatus.FORBIDDEN, {"error": "Forbidden Origin"})
                return False
        return True

    def _check_shutdown_token(self) -> bool:
        referer = self.headers.get("Referer")
        if referer and not self.headers.get("Origin"):
            parsed = urlparse(referer)
            if parsed.scheme != "http" or parsed.netloc.lower() not in self._allowed_hosts():
                self._send_json(HTTPStatus.FORBIDDEN, {"error": "Forbidden Referer"})
                return False
        supplied = (self.headers.get("X-PolyCTF-Shutdown-Token") or "").strip()
        expected = self.server.shutdown_token
        if not supplied or not hmac.compare_digest(supplied, expected):
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Invalid shutdown token"})
            return False
        return True

    def _send_security_headers(self) -> None:
        self.send_header("Content-Security-Policy", CSP_HEADER)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")

    def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(int(status))
        self._send_security_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if not getattr(self, "_head_only", False):
            self.wfile.write(body)

    def _send_static(self, filename: str) -> None:
        if filename not in STATIC_FILES:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Asset not found"})
            return
        target = (STATIC_DIR / filename).resolve()
        if not target.is_relative_to(STATIC_DIR.resolve()) or not target.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Asset not found"})
            return
        data = target.read_bytes()
        cache_ctrl = "no-cache"
        if filename == "index.html":
            text = data.decode("utf-8")
            meta_tag = (
                f'<meta name="polyctf-shutdown-token" content="{self.server.shutdown_token}" />'
                f'\n    <meta name="polyctf-port" content="{self.server.bound_port}" />'
            )
            if "</head>" in text:
                text = text.replace("</head>", f"    {meta_tag}\n  </head>", 1)
            data = text.encode("utf-8")
            cache_ctrl = "no-store"
        ctype = CONTENT_TYPES.get(target.suffix, "application/octet-stream")
        self.send_response(int(HTTPStatus.OK))
        self._send_security_headers()
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache_ctrl)
        self.end_headers()
        if not getattr(self, "_head_only", False):
            self.wfile.write(data)

    def _drain_body(self) -> None:
        """Drain bounded request payload before early HTTP rejections to prevent TCP RST on Windows."""
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            return
        if length > 0:
            try:
                self.rfile.read(min(length, MAX_BODY_BYTES))
            except OSError:
                pass

    def _read_json_body(self, max_bytes: int = MAX_BODY_BYTES) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or "0")
        if length < 0 or length > max_bytes:
            limit_label = "64 KiB" if max_bytes == MAX_BODY_BYTES else f"{max_bytes // (1024 * 1024)} MiB"
            raise PolyCTFSecurityError(f"Request body exceeds {limit_label} limit")
        raw = self.rfile.read(length) if length else b"{}"
        parsed = json.loads(raw.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError("JSON body must be an object")
        return parsed

    @staticmethod
    def _format_doctor_report_txt(payload: dict[str, Any]) -> str:
        doctor = payload.get("doctor", {}) or {}
        smoke = payload.get("smoke")
        lines = [
            "PolyCTF — Relatório de Diagnóstico Local",
            "========================================",
            "",
            "[Versão]",
            f"  Versão: {payload.get('version', '')}",
            "",
            "[Data/Hora UTC]",
            f"  Timestamp: {payload.get('timestamp', '')}",
            "",
            "[Host / SO / Arquitetura / Python]",
            f"  SO do host: {doctor.get('host_os', doctor.get('os', 'desconhecido'))}",
            f"  Plataforma: {doctor.get('platform', 'desconhecido')}",
            f"  Arquitetura: {doctor.get('arch', doctor.get('machine', 'desconhecido'))}",
            f"  Python: {doctor.get('python', 'desconhecido')}",
            f"  Diretório de dados: {doctor.get('data_dir', '')}",
            "",
            "[Driver de VM / Aceleração / CPU]",
            f"  Driver de VM: {doctor.get('vm_runtime', doctor.get('default_runtime', 'desconhecido'))}",
            f"  QEMU: {doctor.get('qemu_binary', 'não encontrado')}",
            f"  Aceleração: {doctor.get('accel', 'desconhecido')}",
            f"  CPU: {doctor.get('cpu_model', 'desconhecido')}",
            f"  CPU ISA: {(doctor.get('cpu_isa') or {}).get('isa_level', (doctor.get('cpu_isa') or {}).get('level', 'desconhecido'))}",
            "",
            "[UEFI / Seed ISO]",
            f"  UEFI/OVMF: {doctor.get('ovmf_path') or 'não detectado'}",
            f"  Backend ISO: {doctor.get('iso_builder') or 'não detectado'}",
            "",
            "[Runtimes e Ferramentas Detectadas]",
        ]
        runtimes = doctor.get("runtimes", {})
        if isinstance(runtimes, dict) and runtimes:
            for name, available in sorted(runtimes.items()):
                lines.append(f"  - {name}: {'disponível' if available else 'ausente'}")
        else:
            lines.append("  - nenhum runtime de host detectado")
        if doctor.get("isa_warning"):
            lines.append(f"  [AVISO ISA] {doctor['isa_warning']}")
        tools = doctor.get("tools", {})
        if isinstance(tools, dict) and tools:
            for name, val in sorted(tools.items()):
                lines.append(f"  - {name}: {val}")
        lines.extend(["", "[Notas]"])
        notes = doctor.get("notes", [])
        if isinstance(notes, list) and notes:
            for note in notes:
                lines.append(f"  - {note}")
        else:
            lines.append("  - sem notas adicionais")
        if smoke is not None:
            lines.extend(["", "[Autoteste / Checks]"])
            if isinstance(smoke, dict):
                lines.append(f"  OK geral: {smoke.get('ok', False)}")
                checks = smoke.get("checks", [])
                if isinstance(checks, list):
                    for chk in checks:
                        if isinstance(chk, dict):
                            status = chk.get("status") or ("ok" if chk.get("ok") else "falha")
                            label = chk.get("name") or chk.get("id") or "check"
                            detail = chk.get("detail") or chk.get("message") or ""
                            lines.append(f"  - [{status}] {label}: {detail}".rstrip(": "))
                        else:
                            lines.append(f"  - {chk}")
            else:
                lines.append(f"  {smoke}")
        return "\n".join(lines) + "\n"

    @staticmethod
    def _decode_b64_payload(raw: Any, label: str) -> bytes:
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError(f"Missing base64 payload for {label}")
        try:
            return base64.b64decode(raw, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise ValueError(f"Invalid base64 payload for {label}") from exc

    @staticmethod
    def _validate_upload_basename(name: str) -> str:
        clean = name.strip()
        if not clean or "/" in clean or "\\" in clean or ".." in clean or "\x00" in clean:
            raise PolyCTFSecurityError(f"Invalid upload filename: {name!r}")
        if Path(clean).name != clean:
            raise PolyCTFSecurityError(f"Invalid upload filename: {name!r}")
        return clean

    def do_HEAD(self) -> None:
        """Serve HTTP HEAD responses with headers identical to GET and no body."""
        self._head_only = True
        try:
            self.do_GET()
        finally:
            self._head_only = False

    def do_GET(self) -> None:
        """Serve static Web UI assets and read-only JSON API endpoints."""
        if not self._check_host():
            return
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        if path in ("/", "/index.html"):
            self._send_static("index.html")
            return
        if path.startswith("/") and path.lstrip("/") in STATIC_FILES:
            self._send_static(path.lstrip("/"))
            return
        if path.startswith("/art/"):
            art_name = path[len("/art/"):]
            if not re.match(r"^[a-z0-9_-]+\.(webp|svg)$", art_name):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid art asset"})
                return
            art_dir = (STATIC_DIR / "art").resolve()
            target = (art_dir / art_name).resolve()
            if not target.is_relative_to(art_dir) or not target.is_file():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Art asset not found"})
                return
            data = target.read_bytes()
            ctype = "image/webp" if art_name.endswith(".webp") else "image/svg+xml"
            self.send_response(int(HTTPStatus.OK))
            self._send_security_headers()
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            if not getattr(self, "_head_only", False):
                self.wfile.write(data)
            return
        if path.startswith("/os_icons/") and path.endswith(".svg"):
            os_id = path[len("/os_icons/") : -len(".svg")]
            if not SAFE_OS_ID_RE.match(os_id):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid os_id"})
                return
            icons_dir = (STATIC_DIR / "os_icons").resolve()
            target = (icons_dir / f"{os_id}.svg").resolve()
            if not target.is_relative_to(icons_dir) or not target.is_file():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Icon not found"})
                return
            data = target.read_bytes()
            self.send_response(int(HTTPStatus.OK))
            self._send_security_headers()
            self.send_header("Content-Type", "image/svg+xml")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            if not getattr(self, "_head_only", False):
                self.wfile.write(data)
            return
        try:
            if path.startswith("/api/academy/article/"):
                art_id = path[len("/api/academy/article/"):].strip("/")
                if not re.fullmatch(r"[a-z0-9_-]+", art_id):
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Article not found"})
                    return
                art_path = (ARTICLES_DIR / f"{art_id}.md").resolve()
                if not art_path.is_relative_to(ARTICLES_DIR.resolve()) or not art_path.is_file():
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Article not found"})
                    return
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "id": art_id,
                        "filename": f"{art_id}.md",
                        "content": art_path.read_text(encoding="utf-8"),
                    },
                )
                return
            if path == "/api/health":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "ok": True,
                        "app": "polyctf",
                        "pid": os.getpid(),
                        "port": self.server.bound_port,
                        "version": __version__,
                    },
                )
                return
            if path == "/api/system/update-check":
                self._send_json(HTTPStatus.OK, check_for_updates())
                return
            if path == "/api/doctor":
                self._send_json(HTTPStatus.OK, self.server.engine.run_doctor())
                return
            if path == "/api/doctor/export":
                fmt = (query.get("format", ["txt"])[0] or "txt").strip().lower()
                if fmt not in ("txt", "json"):
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Unsupported format; use 'txt' or 'json'"})
                    return
                include_smoke = (query.get("include_smoke", ["0"])[0] or "0").strip().lower() in (
                    "1",
                    "true",
                    "yes",
                )
                payload: dict[str, Any] = {
                    "version": __version__,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "doctor": self.server.engine.run_doctor(),
                }
                if include_smoke:
                    payload["smoke"] = self.server.engine.run_doctor_smoke()
                if fmt == "json":
                    body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
                    ctype = "application/json; charset=utf-8"
                    fname = "polyctf-diagnostico.json"
                else:
                    body = self._format_doctor_report_txt(payload).encode("utf-8")
                    ctype = "text/plain; charset=utf-8"
                    fname = "polyctf-diagnostico.txt"
                self.send_response(int(HTTPStatus.OK))
                self._send_security_headers()
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                if not getattr(self, "_head_only", False):
                    self.wfile.write(body)
                return
            if path == "/api/catalog":
                self._send_json(HTTPStatus.OK, self.server.engine.get_catalog())
                return
            if path == "/api/taxonomy":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "os_roles": {k: list(v) for k, v in OS_ROLE_CATALOG.items()},
                        "runtimes": list(RUNTIME_TAXONOMY),
                        "infra": INFRA_TAXONOMY,
                        "difficulties": DIFFICULTY_LABELS,
                        "content_classes": list(CONTENT_CLASSES),
                    },
                )
                return
            if path == "/api/tracks":
                section = query.get("section", [None])[0]
                os_id = query.get("os_id", [None])[0]
                host_os = query.get("host_os", [None])[0]
                mode = query.get("mode", [None])[0]
                difficulty = query.get("difficulty", [None])[0]
                focus = query.get("focus", [None])[0]
                catalog = {k: v.to_dict() for k, v in load_image_catalog().items()}
                tracks = [
                    t.to_dict()
                    for t in self.server.engine.list_tracks(
                        section=section,
                        os_id=os_id,
                        host_os=host_os,
                        mode=mode,
                        difficulty=difficulty,
                        focus=focus,
                    )
                ]
                self._send_json(HTTPStatus.OK, {"tracks": tracks, "os_catalog": catalog})
                return
            if path.startswith("/api/tracks/"):
                tail = path[len("/api/tracks/") :].strip("/")
                if tail.endswith("/intro"):
                    tid = tail[: -len("/intro")].strip("/")
                    trk = self.server.engine.get_track(tid)
                    self._send_json(HTTPStatus.OK, {"track_id": trk.track_id, "content": read_track_intro(trk)})
                    return
                if tail.endswith("/cover.svg"):
                    tid = tail[: -len("/cover.svg")].strip("/")
                    trk = self.server.engine.get_track(tid)
                    cover_path = (trk.root_dir / "cover.svg").resolve()
                    if not cover_path.is_relative_to(trk.root_dir.resolve()) or not cover_path.is_file():
                        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Cover not found"})
                        return
                    data = cover_path.read_bytes()
                    self.send_response(int(HTTPStatus.OK))
                    self._send_security_headers()
                    self.send_header("Content-Type", "image/svg+xml")
                    self.send_header("Content-Length", str(len(data)))
                    self.send_header("Cache-Control", "no-cache")
                    self.end_headers()
                    if not getattr(self, "_head_only", False):
                        self.wfile.write(data)
                    return
                tut_parts = [p for p in tail.split("/") if p]
                if len(tut_parts) == 3 and tut_parts[1] == "tutorial":
                    trk = self.server.engine.get_track(tut_parts[0])
                    lvl = int(tut_parts[2])
                    if lvl < 1:
                        raise ValueError("Invalid tutorial level")
                    tut_path = (trk.root_dir / "tutorial" / f"level-{lvl}.md").resolve()
                    if not tut_path.is_relative_to(trk.root_dir.resolve()) or not tut_path.is_file():
                        self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Tutorial level-{lvl}.md not found"})
                        return
                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "track_id": trk.track_id,
                            "level": lvl,
                            "content": tut_path.read_text(encoding="utf-8"),
                        },
                    )
                    return
                self._send_json(HTTPStatus.OK, self.server.engine.get_track(tail).to_dict())
                return
            if path.startswith("/api/compare/"):
                track_id = path[len("/api/compare/") :].strip("/")
                os_param = query.get("os", [None])[0]
                os_ids = [o.strip() for o in os_param.split(",") if o.strip()] if os_param else None
                self._send_json(HTTPStatus.OK, self.server.engine.compare_track(track_id, os_ids=os_ids))
                return
            if path.startswith("/api/dossier/"):
                track_id = path[len("/api/dossier/") :].strip("/")
                self._send_json(HTTPStatus.OK, self.server.engine.get_dossier(track_id))
                return
            if path.startswith("/api/almanac/"):
                track_id = path[len("/api/almanac/") :].strip("/")
                volume = query.get("volume", [None])[0]
                self._send_json(HTTPStatus.OK, self.server.engine.get_almanac(track_id, volume=volume))
                return
            if path.startswith("/api/leaks/"):
                parts = [p for p in path[len("/api/leaks/") :].split("/") if p]
                if len(parts) != 2:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Expected /api/leaks/<track>/<file>"})
                    return
                track_id, req_file = parts[0], parts[1]
                fname, blob = self.server.engine.get_leak_file(track_id, req_file)
                digest = hashlib.sha256(blob).hexdigest()
                fmt = (query.get("format", [""])[0] or "").strip().lower()
                if fmt == "json":
                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "filename": fname,
                            "sha256": digest,
                            "size": len(blob),
                            "content": blob.decode("utf-8", errors="replace"),
                            "download_url": f"/api/leaks/{track_id}/{fname}",
                        },
                    )
                    return
                self.send_response(int(HTTPStatus.OK))
                self._send_security_headers()
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
                self.send_header("X-PolyCTF-SHA256", digest)
                self.send_header("Content-Length", str(len(blob)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                if not getattr(self, "_head_only", False):
                    self.wfile.write(blob)
                return
            if path.startswith("/api/writeup/"):
                parts = [p for p in path[len("/api/writeup/") :].split("/") if p]
                if len(parts) != 3:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Expected /api/writeup/<track>/<os>/<level>"})
                    return
                reveal = query.get("reveal", ["0"])[0] in ("1", "true", "yes")
                res = self.server.engine.get_writeup(parts[0], parts[1], int(parts[2]), reveal=reveal)
                self._send_json(HTTPStatus.OK, res)
                return
            if path == "/api/attackbox/status":
                self._send_json(HTTPStatus.OK, self.server.engine.attackbox_status())
                return
            if path == "/api/hq/status":
                self._send_json(HTTPStatus.OK, hq_operator.hq_status())
                return
            if path == "/api/state":
                self._send_json(HTTPStatus.OK, self.server.engine.state_snapshot())
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found"})
        except KeyError as exc:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc)})
        except (PolyCTFSecurityError, ValueError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

    def do_POST(self) -> None:
        """Handle CSRF-protected VM/container lifecycle, smoke test, shutdown, and flag mutations."""
        if not self._check_host() or not self._check_csrf():
            self._drain_body()
            return
        path = urlparse(self.path).path
        try:
            if path == "/api/packages/import":
                body = self._read_json_body()
                src = str(body.get("source", "")).strip()
                if not src:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Missing source path"})
                    return
                dest_dir = self.server.engine.user_tracks_dir
                spec = import_declarative_package(src, dest_dir)
                if hasattr(self.server.engine, "reload_tracks"):
                    self.server.engine.reload_tracks()
                self._send_json(HTTPStatus.OK, {"ok": True, "track": spec.to_dict()})
                return
            if path == "/api/packages/upload":
                body = self._read_json_body(max_bytes=MAX_UPLOAD_BODY_BYTES)
                dest_dir = self.server.engine.user_tracks_dir
                if "files" in body:
                    entries = body.get("files")
                    if not isinstance(entries, list) or not entries:
                        raise ValueError("Upload 'files' must be a non-empty list")
                    if len(entries) > MAX_FILES:
                        raise PolyCTFSecurityError(f"Upload exceeds {MAX_FILES} file limit")
                    total_bytes = 0
                    with tempfile.TemporaryDirectory(prefix="polyctf-upload-") as tmp:
                        stage_dir = Path(tmp) / "pkg"
                        stage_dir.mkdir(parents=True, exist_ok=True)
                        for idx, entry in enumerate(entries):
                            if not isinstance(entry, dict):
                                raise ValueError(f"Invalid file entry at index {idx}")
                            rel_raw = str(entry.get("path", ""))
                            if not rel_raw or "\\" in rel_raw or "\x00" in rel_raw:
                                raise PolyCTFSecurityError(f"Unsafe upload path: {rel_raw!r}")
                            rel_path = Path(rel_raw)
                            if rel_path.is_absolute() or not rel_path.parts:
                                raise PolyCTFSecurityError(f"Absolute or empty upload path: {rel_raw!r}")
                            for part in rel_path.parts:
                                if part in ("", ".", ".."):
                                    raise PolyCTFSecurityError(f"Unsafe upload path component: {part!r}")
                            data = self._decode_b64_payload(entry.get("content_base64"), rel_raw)
                            total_bytes += len(data)
                            if total_bytes > MAX_UNPACKED_BYTES:
                                raise PolyCTFSecurityError("Upload exceeds 32 MiB unpacked limit")
                            target = ensure_within(stage_dir, rel_path)
                            target.parent.mkdir(parents=True, exist_ok=True)
                            target.write_bytes(data)
                        spec = import_declarative_package(stage_dir, dest_dir)
                elif "filename" in body and "content_base64" in body:
                    clean_name = self._validate_upload_basename(str(body.get("filename", "")))
                    data = self._decode_b64_payload(body.get("content_base64"), clean_name)
                    if len(data) > MAX_UNPACKED_BYTES:
                        raise PolyCTFSecurityError("Upload exceeds 32 MiB limit")
                    with tempfile.TemporaryDirectory(prefix="polyctf-upload-") as tmp:
                        tmp_file = ensure_within(Path(tmp), Path(clean_name))
                        tmp_file.write_bytes(data)
                        spec = import_declarative_package(tmp_file, dest_dir)
                else:
                    raise ValueError("Provide either 'filename' + 'content_base64' or 'files'")
                if hasattr(self.server.engine, "reload_tracks"):
                    self.server.engine.reload_tracks()
                self._send_json(HTTPStatus.OK, {"ok": True, "track": spec.to_dict()})
                return
            if path == "/api/shutdown":
                self._drain_body()
                if not self._check_shutdown_token():
                    return
                self._send_json(HTTPStatus.OK, {"ok": True, "status": "shutting_down"})
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            body = self._read_json_body()
            if path == "/api/system/clean":
                self._send_json(HTTPStatus.OK, self.server.engine.clean(runtime_log=log_file_path()))
                return
            if path == "/api/system/distclean":
                if body.get("confirm") is not True:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"ok": False, "error": "Confirmação explícita obrigatória ({'confirm': true})."},
                    )
                    return
                self._send_json(HTTPStatus.OK, self.server.engine.distclean())
                return
            if path == "/api/system/update":
                code, payload = apply_self_update()
                self._send_json(HTTPStatus(code), payload)
                if code == 200 and payload.get("restarting"):
                    def _restart() -> None:
                        os.execv(sys.executable, [sys.executable, *sys.argv])

                    timer = threading.Timer(0.5, _restart)
                    timer.daemon = True
                    timer.start()
                return
            if path == "/api/doctor/smoke":
                timeout = float(body.get("timeout_sec", 5.0))
                self._send_json(HTTPStatus.OK, self.server.engine.run_doctor_smoke(timeout_sec=timeout))
                return
            if path == "/api/vm/up":
                res = self.server.engine.up_vm(
                    track_id=str(body.get("track_id", "")),
                    os_id=str(body.get("os_id", "")),
                    dry_run=bool(body.get("dry_run", False)),
                    ram_mb=int(body.get("ram_mb", 1024)),
                    cpus=int(body.get("cpus", 2)),
                    runtime=str(body.get("runtime", "qemu")),
                    allow_system_containers=bool(body.get("allow_system_containers", False)),
                )
                self._send_json(HTTPStatus.OK, res)
                return
            if path == "/api/vm/down":
                runtime_val = body.get("runtime")
                res = self.server.engine.down_vm(
                    track_id=str(body.get("track_id", "")),
                    os_id=str(body.get("os_id", "")),
                    runtime=str(runtime_val) if runtime_val else None,
                )
                self._send_json(HTTPStatus.OK, res)
                return
            if path == "/api/vm/reset":
                res = self.server.engine.reset_vm(
                    track_id=str(body.get("track_id", "")),
                    os_id=str(body.get("os_id", "")),
                    dry_run=bool(body.get("dry_run", False)),
                    runtime=str(body.get("runtime", "qemu")),
                    allow_system_containers=bool(body.get("allow_system_containers", False)),
                )
                self._send_json(HTTPStatus.OK, res)
                return
            if path == "/api/attackbox/up":
                res = self.server.engine.attackbox_up(
                    os_id=str(body.get("os_id", "")),
                    mode=str(body.get("mode", "vm")),
                    dry_run=bool(body.get("dry_run", False)),
                    ram_mb=int(body.get("ram_mb", 1024)),
                    cpus=int(body.get("cpus", 2)),
                    allow_system_containers=bool(body.get("allow_system_containers", False)),
                )
                self._send_json(HTTPStatus.OK, res)
                return
            if path == "/api/attackbox/down":
                self._send_json(HTTPStatus.OK, self.server.engine.attackbox_down())
                return
            if path.startswith("/api/tracks/") and path.endswith("/verify"):
                track_id = path[len("/api/tracks/") : -len("/verify")].strip("/")
                try:
                    result = self.server.engine.verify_track(track_id, builtin_only=True)
                except PolyCTFSecurityError as exc:
                    self._send_json(HTTPStatus.FORBIDDEN, {"error": str(exc)})
                    return
                self._send_json(HTTPStatus.OK, result)
                return
            if path == "/api/hq/ask":
                level = body.get("level")
                res = hq_operator.hq_ask(
                    self.server.engine,
                    track_id=str(body.get("track_id", "")),
                    question=str(body.get("question", "")),
                    os_id=str(body["os_id"]) if body.get("os_id") else None,
                    level=int(level) if level is not None else None,
                )
                self._send_json(HTTPStatus.OK, res)
                return
            if path in ("/api/flags/submit", "/api/flag/submit"):
                res = self.server.engine.submit_flag(
                    track_id=str(body.get("track_id", "")),
                    os_id=str(body.get("os_id", "")),
                    level=body.get("level"),
                    flag=str(body.get("flag", "")),
                )
                self._send_json(HTTPStatus.OK, res)
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found"})
        except KeyError as exc:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": str(exc)})
        except (PolyCTFSecurityError, FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})


def create_web_server(
    engine: PolyCTFEngine | None = None,
    port: int = DEFAULT_WEB_PORT,
    bind_host: str = "127.0.0.1",
    fallback_ephemeral: bool = False,
) -> PolyCTFHTTPServer:
    """Create a configured loopback-only PolyCTFHTTPServer instance."""
    eng = engine or PolyCTFEngine()
    try:
        return PolyCTFHTTPServer(port=port, engine=eng, bind_host=bind_host)
    except OSError:
        if fallback_ephemeral and port != 0:
            return PolyCTFHTTPServer(port=0, engine=eng, bind_host=bind_host)
        raise


def run_web_server(
    engine: PolyCTFEngine | None = None,
    port: int = DEFAULT_WEB_PORT,
    record_state: bool = False,
    open_browser: bool = False,
) -> None:
    """Start the local PolyCTF Web UI server until interrupted or /api/shutdown."""
    import webbrowser

    server = create_web_server(
        engine=engine, port=port, bind_host="127.0.0.1", fallback_ephemeral=True
    )
    url = f"http://127.0.0.1:{server.bound_port}"
    if record_state:
        write_web_state(server.bound_port, server.shutdown_token)
    print(f"PolyCTF Web UI listening at {url} (Ctrl+C to stop)", flush=True)
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if record_state:
            clear_web_state(expected_pid=os.getpid())
