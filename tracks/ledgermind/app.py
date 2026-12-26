"""Self-contained HTTP + SQLite target for ledgermind."""

from __future__ import annotations

import json
import os
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DEFAULT_FLAG_DIR = Path("/var/lib/polyctf")
DEFAULT_RECEIPT = "LEDGER{real_active_users_0007_audit_ok}"


def _read_receipt(flag_dir: Path | None = None, receipt: str | None = None) -> str:
    if receipt:
        return receipt
    base = flag_dir or Path(os.environ.get("POLYCTF_FLAG_DIR", str(DEFAULT_FLAG_DIR)))
    candidate = base / "audit_receipt.txt"
    if candidate.is_file():
        val = candidate.read_text(encoding="utf-8").strip()
        if val:
            return val
    return os.environ.get("LEDGER_AUDIT_RECEIPT", DEFAULT_RECEIPT)


def init_db(receipt: str) -> sqlite3.Connection:
    """Initialize in-memory SQLite database with public metrics and internal audit secret."""
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.executescript(
        """
        CREATE TABLE public_metrics (
            id INTEGER PRIMARY KEY,
            plan TEXT NOT NULL,
            reported_users INTEGER NOT NULL
        );
        CREATE TABLE internal_audit (
            id INTEGER PRIMARY KEY,
            record_key TEXT NOT NULL,
            record_value TEXT NOT NULL
        );
        INSERT INTO public_metrics (plan, reported_users) VALUES
            ('free', 8420),
            ('pro', 1650);
        """
    )
    conn.execute(
        "INSERT INTO internal_audit (record_key, record_value) VALUES (?, ?)",
        ("audit_receipt", receipt),
    )
    conn.commit()
    return conn


def make_handler(conn: sqlite3.Connection):
    class LedgerHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: object) -> None:
            return

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if parsed.path != "/api/metrics":
                self.send_response(404)
                self.end_headers()
                return
            plan = parse_qs(parsed.query).get("plan", ["pro"])[0]
            try:
                sql = f"SELECT plan, reported_users FROM public_metrics WHERE plan = '{plan}'"
                rows = conn.execute(sql).fetchall()
                payload = {"plan": plan, "rows": rows}
                status = 200
            except sqlite3.Error as exc:
                payload = {"error": str(exc)}
                status = 400
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return LedgerHandler


def run_server(
    port: int = 8091,
    receipt: str | None = None,
    flag_dir: Path | None = None,
) -> ThreadingHTTPServer:
    """Create a loopback-only HTTP + SQLite server for ledgermind."""
    token = _read_receipt(flag_dir=flag_dir, receipt=receipt)
    conn = init_db(token)
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(conn))


if __name__ == "__main__":
    srv = run_server(int(os.environ.get("PORT", "8091")))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
