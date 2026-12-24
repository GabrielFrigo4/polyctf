"""Educational local ticketing service for PolyCTF pilot-01 level 1."""

from __future__ import annotations

import json
import os
import sqlite3
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

SEED_PATH = Path(__file__).resolve().parent / "seed.sql"


def read_level_flag() -> str:
    """Read flag1.txt from POLYCTF_FLAG_DIR or /var/lib/polyctf."""
    flag_dir = Path(os.environ.get("POLYCTF_FLAG_DIR", "/var/lib/polyctf"))
    target = flag_dir / "flag1.txt"
    return target.read_text(encoding="utf-8").strip() if target.is_file() else "FLAG_NOT_PROVISIONED"


def init_db(db_path: Path) -> sqlite3.Connection:
    """Initialize the local SQLite database with seed.sql."""
    conn = sqlite3.connect(db_path, check_same_thread=False)
    try:
        conn.row_factory = sqlite3.Row
        conn.executescript(SEED_PATH.read_text(encoding="utf-8"))
        conn.commit()
        return conn
    except BaseException:
        conn.close()
        raise


class MeridianWebServer(ThreadingHTTPServer):
    """Loopback-only HTTP server holding the SQLite connection."""

    allow_reuse_address = True

    def __init__(self, port: int, db_path: Path) -> None:
        self.conn = init_db(db_path)
        super().__init__(("127.0.0.1", port), MeridianHandler)

    def server_close(self) -> None:
        """Close the SQLite connection and release the listening socket."""
        try:
            if getattr(self, "conn", None) is not None:
                self.conn.close()
        finally:
            super().server_close()


class MeridianHandler(BaseHTTPRequestHandler):
    """HTTP handler exposing ticket listing and role-checked export endpoint."""

    server: MeridianWebServer

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(int(status))
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        """Serve health, ticket lookup, and admin export routes."""
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        if parsed.path == "/":
            self._send_json(HTTPStatus.OK, {"service": "meridian-portal", "status": "ok"})
            return
        if parsed.path == "/tickets":
            raw_id = (params.get("id") or [""])[0]
            if raw_id.isdigit():
                rows = self.server.conn.execute(
                    "SELECT id, owner, title, status FROM tickets WHERE id = ?",
                    (int(raw_id),),
                ).fetchall()
            else:
                rows = self.server.conn.execute(
                    "SELECT id, owner, title, status FROM tickets WHERE owner != 'admin' ORDER BY id"
                ).fetchall()
            self._send_json(HTTPStatus.OK, {"tickets": [dict(r) for r in rows]})
            return
        if parsed.path == "/admin/export":
            role = (self.headers.get("X-Meridian-Role") or "").strip().lower()
            if role != "auditor":
                self._send_json(HTTPStatus.FORBIDDEN, {"error": "Auditor role header required"})
                return
            self._send_json(HTTPStatus.OK, {"export": "authorized", "flag": read_level_flag()})
            return
        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})


def main() -> int:
    """Run the Meridian portal on 127.0.0.1:8081."""
    port = int(os.environ.get("MERIDIAN_PORT", "8081"))
    db_path = Path(os.environ.get("MERIDIAN_DB", "/tmp/meridian_tickets.db"))
    srv = MeridianWebServer(port=port, db_path=db_path)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
