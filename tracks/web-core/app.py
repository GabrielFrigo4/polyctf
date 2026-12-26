"""Runnable Python + SQLite lab service for PolyCTF track web-core (Glass Console)."""

from __future__ import annotations

import hmac
import json
import os
import sqlite3
from hashlib import sha256
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from string import Template
from urllib.parse import parse_qs, urlparse

DEFAULT_PORT = 8101
DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")
TRACK_DIR = Path(__file__).resolve().parent
LEAKS_DIR = TRACK_DIR / "leaks"
HMAC_SECRET = b"glass-console-local-audit-key-2026"
PORTAL_TOKEN = "ops-audit-2026"


def load_flag(flag_file: str, default_value: str, flag_dir: Path | None = None) -> str:
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    candidate = base / flag_file
    if candidate.is_file():
        text = candidate.read_text(encoding="utf-8").strip()
        if text:
            return text
    return default_value


def _init_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE accounts (
            id INTEGER PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            role TEXT NOT NULL,
            owner_scope TEXT NOT NULL
        );
        CREATE TABLE records (
            id INTEGER PRIMARY KEY,
            owner TEXT NOT NULL,
            title TEXT NOT NULL,
            classification TEXT NOT NULL
        );
        INSERT INTO accounts (id, username, role, owner_scope) VALUES
            (1, 'guest', 'guest', 'public'),
            (2, 'analyst', 'analyst', 'team-alpha'),
            (3, 'admin', 'admin', 'ops-core');
        INSERT INTO records (id, owner, title, classification) VALUES
            (1, 'ops-core', 'Diagnostico de Sessao', 'restricted'),
            (2, 'team-alpha', 'Resumo Operacional', 'internal'),
            (3, 'public', 'Status Geral', 'public');
        """
    )
    return conn


def make_audit_signature(scope: str) -> str:
    return hmac.new(HMAC_SECRET, scope.encode("utf-8"), sha256).hexdigest()


def create_server(port: int = DEFAULT_PORT, flag_dir: Path | None = None) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP + SQLite server for track web-core."""
    conn = _init_db()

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
                        "track": "web-core",
                        "codename": "Glass Console",
                        "stack": "python-sqlite",
                        "routes": [
                            "/api/l1/admin",
                            "/api/l2/records",
                            "/api/l3/config",
                            "/api/l4/audit",
                        ],
                    },
                )
                return

            if parsed.path == "/api/l1/admin":
                role = (self.headers.get("X-Role") or "").strip().lower()
                row = conn.execute(
                    "SELECT username, role, owner_scope FROM accounts WHERE role = ?",
                    (role,),
                ).fetchone()
                if row and row["role"] == "admin":
                    flag_val = load_flag("flag1.txt", "POLYCTF{web-core-l1-default}", flag_dir)
                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "ok": True,
                            "level": "flag1.txt",
                            "account": dict(row),
                            "flag": flag_val,
                        },
                    )
                    return
                self._send_json(
                    HTTPStatus.FORBIDDEN,
                    {"ok": False, "error": "admin_role_required"},
                )
                return

            if parsed.path == "/api/l2/records":
                raw_id = qs.get("id", [""])[0].strip()
                if not raw_id.isdigit():
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"ok": False, "error": "numeric_record_id_required"},
                    )
                    return
                rec_id = int(raw_id)
                row = conn.execute(
                    "SELECT id, owner, title, classification FROM records WHERE id = ?",
                    (rec_id,),
                ).fetchone()
                if not row:
                    self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "record_not_found"})
                    return
                scope = (self.headers.get("X-Owner-Scope") or "").strip()
                if row["classification"] == "restricted" and scope != row["owner"]:
                    self._send_json(
                        HTTPStatus.FORBIDDEN,
                        {"ok": False, "error": "record_scope_denied"},
                    )
                    return
                if rec_id == 1:
                    flag_val = load_flag("flag2.txt", "POLYCTF{web-core-l2-default}", flag_dir)
                    self._send_json(
                        HTTPStatus.OK,
                        {"ok": True, "level": "flag2.txt", "record": dict(row), "flag": flag_val},
                    )
                    return
                self._send_json(HTTPStatus.OK, {"ok": True, "record": dict(row)})
                return

            if parsed.path == "/api/l3/config":
                token = (self.headers.get("X-Portal-Token") or "").strip()
                if not hmac.compare_digest(token, PORTAL_TOKEN):
                    self._send_json(
                        HTTPStatus.UNAUTHORIZED,
                        {"ok": False, "error": "invalid_portal_token"},
                    )
                    return
                label = qs.get("env", ["sandbox"])[0].strip() or "sandbox"
                rendered = Template("portal-profile:$env").safe_substitute(env=label)
                flag_val = load_flag("flag3.txt", "POLYCTF{web-core-l3-default}", flag_dir)
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "ok": True,
                        "level": "flag3.txt",
                        "profile": rendered,
                        "flag": flag_val,
                    },
                )
                return

            if parsed.path == "/api/l4/audit":
                scope = (self.headers.get("X-Session-Scope") or "").strip()
                sig = (self.headers.get("X-Session-Sig") or "").strip()
                expected_sig = make_audit_signature(scope)
                if scope != "readonly-verified" or not hmac.compare_digest(sig, expected_sig):
                    self._send_json(
                        HTTPStatus.FORBIDDEN,
                        {"ok": False, "error": "invalid_session_signature"},
                    )
                    return
                flag_val = load_flag("flag4.txt", "POLYCTF{web-core-l4-default}", flag_dir)
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "ok": True,
                        "level": "flag4.txt",
                        "scope": scope,
                        "flag": flag_val,
                    },
                )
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
