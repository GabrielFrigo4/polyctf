"""SQLite state persistence for PolyCTF solves, instances, and imported tracks."""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from polyctf.core.security import validate_identifier, validate_level

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS solves (
    track_id TEXT NOT NULL,
    os_id TEXT NOT NULL,
    level INTEGER NOT NULL,
    points INTEGER NOT NULL,
    solved_at TEXT NOT NULL,
    PRIMARY KEY (track_id, os_id, level)
);
CREATE TABLE IF NOT EXISTS instances (
    instance_id TEXT PRIMARY KEY,
    track_id TEXT NOT NULL,
    os_id TEXT NOT NULL,
    pid INTEGER,
    status TEXT NOT NULL,
    overlay_path TEXT NOT NULL,
    seed_path TEXT NOT NULL,
    ports_json TEXT NOT NULL,
    serial_sock TEXT NOT NULL,
    monitor_sock TEXT NOT NULL,
    started_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS imported_tracks (
    track_id TEXT PRIMARY KEY,
    source_url TEXT NOT NULL,
    local_path TEXT NOT NULL,
    imported_at TEXT NOT NULL
);
"""


def get_data_dir() -> Path:
    """Return the XDG-compliant PolyCTF data directory, honoring POLYCTF_HOME."""
    override = os.environ.get("POLYCTF_HOME")
    if override:
        base = Path(override).expanduser()
    else:
        xdg = os.environ.get("XDG_DATA_HOME")
        root = Path(xdg).expanduser() if xdg else Path.home() / ".local" / "share"
        base = root / "polyctf"
    base.mkdir(parents=True, exist_ok=True)
    return base


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _pid_alive(pid: int | None) -> bool:
    if pid is None or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


class StateStore:
    """SQLite-backed state store for solves, VM instances, and track registry."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path or (get_data_dir() / "state.db")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA_SQL)
        try:
            os.chmod(self.db_path, 0o600)
        except OSError:
            pass

    def record_solve(self, track_id: str, os_id: str, level: int, points: int) -> bool:
        """Record a level solve idempotently. Returns True if newly recorded."""
        clean_track = validate_identifier(track_id, "track_id")
        clean_os = validate_identifier(os_id, "os_id")
        clean_level = validate_level(level)
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO solves (track_id, os_id, level, points, solved_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (clean_track, clean_os, clean_level, int(points), _utc_now()),
            )
            return cur.rowcount > 0

    def get_solves(self, track_id: str | None = None) -> list[dict[str, Any]]:
        """Return recorded solves ordered by track, OS, and level."""
        query = "SELECT track_id, os_id, level, points, solved_at FROM solves"
        params: tuple[Any, ...] = ()
        if track_id is not None:
            query += " WHERE track_id = ?"
            params = (validate_identifier(track_id, "track_id"),)
        query += " ORDER BY track_id, os_id, level"
        with self._connect() as conn:
            return [dict(row) for row in conn.execute(query, params).fetchall()]

    def total_score(self) -> int:
        """Return total points accumulated across all solves."""
        with self._connect() as conn:
            row = conn.execute("SELECT COALESCE(SUM(points), 0) AS total FROM solves").fetchone()
            return int(row["total"]) if row else 0

    def upsert_instance(self, record: dict[str, Any]) -> None:
        """Insert or update a VM instance runtime record."""
        instance_id = f"{validate_identifier(record['track_id'], 'track_id')}-{validate_identifier(record['os_id'], 'os_id')}"
        ports_json = json.dumps(record.get("ports", {}), sort_keys=True)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO instances (
                    instance_id, track_id, os_id, pid, status,
                    overlay_path, seed_path, ports_json, serial_sock, monitor_sock, started_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(instance_id) DO UPDATE SET
                    pid=excluded.pid, status=excluded.status, overlay_path=excluded.overlay_path,
                    seed_path=excluded.seed_path, ports_json=excluded.ports_json,
                    serial_sock=excluded.serial_sock, monitor_sock=excluded.monitor_sock,
                    started_at=excluded.started_at
                """,
                (
                    instance_id,
                    record["track_id"],
                    record["os_id"],
                    record.get("pid"),
                    str(record.get("status", "stopped")),
                    str(record.get("overlay_path", "")),
                    str(record.get("seed_path", "")),
                    ports_json,
                    str(record.get("serial_sock", "")),
                    str(record.get("monitor_sock", "")),
                    str(record.get("started_at") or _utc_now()),
                ),
            )

    def get_instance(self, track_id: str, os_id: str) -> dict[str, Any] | None:
        """Fetch a single VM instance record by track and OS."""
        instance_id = f"{validate_identifier(track_id, 'track_id')}-{validate_identifier(os_id, 'os_id')}"
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM instances WHERE instance_id = ?",
                (instance_id,),
            ).fetchone()
            return self._decode_instance(row) if row else None

    def list_instances(self) -> list[dict[str, Any]]:
        """List all tracked VM instances."""
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM instances ORDER BY instance_id").fetchall()
            return [self._decode_instance(r) for r in rows]

    def delete_instance(self, track_id: str, os_id: str) -> None:
        """Delete a VM instance record."""
        instance_id = f"{validate_identifier(track_id, 'track_id')}-{validate_identifier(os_id, 'os_id')}"
        with self._connect() as conn:
            conn.execute("DELETE FROM instances WHERE instance_id = ?", (instance_id,))

    def reconcile_stale_pids(self) -> list[str]:
        """Mark running instances with dead PIDs as stopped and return their IDs."""
        reconciled: list[str] = []
        with self._connect() as conn:
            rows = conn.execute("SELECT instance_id, pid FROM instances WHERE status = 'running'").fetchall()
            for row in rows:
                if not _pid_alive(row["pid"]):
                    conn.execute(
                        "UPDATE instances SET status = 'stopped', pid = NULL WHERE instance_id = ?",
                        (row["instance_id"],),
                    )
                    reconciled.append(str(row["instance_id"]))
        return reconciled

    def register_imported_track(self, track_id: str, source_url: str, local_path: Path) -> None:
        """Persist metadata for an imported external Track Pack."""
        clean_id = validate_identifier(track_id, "track_id")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO imported_tracks (track_id, source_url, local_path, imported_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(track_id) DO UPDATE SET
                    source_url=excluded.source_url, local_path=excluded.local_path,
                    imported_at=excluded.imported_at
                """,
                (clean_id, source_url, str(local_path), _utc_now()),
            )

    @staticmethod
    def _decode_instance(row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        item["ports"] = json.loads(item.pop("ports_json", "{}"))
        return item
