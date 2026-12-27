"""SQLite state persistence for PolyCTF solves, instances, and imported tracks."""

from __future__ import annotations

import json
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from polyctf.core.catalog import normalize_os_id
from polyctf.core.security import validate_identifier, validate_level

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS solves (
    track_id TEXT NOT NULL,
    os_id TEXT NOT NULL,
    level INTEGER NOT NULL,
    points INTEGER NOT NULL,
    solved_at TEXT NOT NULL,
    runtime TEXT NOT NULL DEFAULT 'qemu',
    section TEXT NOT NULL DEFAULT 'vms',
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
    started_at TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'target',
    runtime TEXT NOT NULL DEFAULT 'qemu',
    host_os TEXT NOT NULL DEFAULT 'unknown',
    ssh_command TEXT NOT NULL DEFAULT '',
    console_command TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS imported_tracks (
    track_id TEXT PRIMARY KEY,
    source_url TEXT NOT NULL,
    local_path TEXT NOT NULL,
    imported_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS os_health (
    os_id TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    detail TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);
"""

VALID_OS_HEALTH_STATUSES: frozenset[str] = frozenset({"ok", "error", "unsupported_isa"})

SOLVES_MIGRATIONS = (
    ("runtime", "TEXT NOT NULL DEFAULT 'qemu'"),
    ("section", "TEXT NOT NULL DEFAULT 'vms'"),
)

INSTANCES_MIGRATIONS = (
    ("role", "TEXT NOT NULL DEFAULT 'target'"),
    ("runtime", "TEXT NOT NULL DEFAULT 'qemu'"),
    ("host_os", "TEXT NOT NULL DEFAULT 'unknown'"),
    ("ssh_command", "TEXT NOT NULL DEFAULT ''"),
    ("console_command", "TEXT NOT NULL DEFAULT ''"),
)


from polyctf.core.paths import get_state_dir


def get_data_dir() -> Path:
    """Return the XDG-compliant PolyCTF state directory (honoring POLYCTF_STATE_DIR / POLYCTF_HOME)."""
    return get_state_dir()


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


def _make_instance_id(role: str, runtime: str, track_id: str, os_id: str) -> str:
    clean_role = validate_identifier(role, "role")
    clean_runtime = validate_identifier(runtime, "runtime")
    clean_track = validate_identifier(track_id, "track_id")
    clean_os = normalize_os_id(validate_identifier(os_id, "os_id"))
    return f"{clean_role}:{clean_runtime}:{clean_track}:{clean_os}"


class StateStore:
    """SQLite-backed state store for solves, VM/container instances, and track registry."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path or (get_data_dir() / "state.db")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @contextmanager
    def _session(self) -> Iterator[sqlite3.Connection]:
        conn = self._connect()
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._session() as conn:
            conn.executescript(SCHEMA_SQL)
            self._migrate_columns(conn, "solves", SOLVES_MIGRATIONS)
            self._migrate_columns(conn, "instances", INSTANCES_MIGRATIONS)
        try:
            os.chmod(self.db_path, 0o600)
        except OSError:
            pass

    @staticmethod
    def _migrate_columns(conn: sqlite3.Connection, table: str, specs: tuple[tuple[str, str], ...]) -> None:
        existing = {str(row["name"]) for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        for col_name, col_def in specs:
            if col_name not in existing:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}")

    def record_solve(
        self,
        track_id: str,
        os_id: str,
        level: int,
        points: int,
        runtime: str = "qemu",
        section: str = "vms",
    ) -> bool:
        """Record a level solve idempotently. Returns True if newly recorded."""
        clean_track = validate_identifier(track_id, "track_id")
        clean_os = normalize_os_id(validate_identifier(os_id, "os_id"))
        clean_level = validate_level(level)
        clean_runtime = validate_identifier(runtime, "runtime")
        clean_section = validate_identifier(section, "section")
        with self._session() as conn:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO solves (track_id, os_id, level, points, solved_at, runtime, section)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (clean_track, clean_os, clean_level, int(points), _utc_now(), clean_runtime, clean_section),
            )
            return cur.rowcount > 0

    def is_level_solved(self, track_id: str, os_id: str, level: int) -> bool:
        """Return True if the given track/os/level tuple is recorded as solved."""
        clean_track = validate_identifier(track_id, "track_id")
        clean_os = normalize_os_id(validate_identifier(os_id, "os_id"))
        clean_level = validate_level(level)
        candidates = (clean_os, "debian64") if clean_os == "debian" else (clean_os,)
        placeholders = ",".join("?" for _ in candidates)
        with self._session() as conn:
            row = conn.execute(
                f"SELECT 1 FROM solves WHERE track_id = ? AND level = ? AND os_id IN ({placeholders}) LIMIT 1",
                (clean_track, clean_level, *candidates),
            ).fetchone()
            return row is not None

    def get_solves(self, track_id: str | None = None) -> list[dict[str, Any]]:
        """Return recorded solves ordered by track, OS, and level."""
        query = "SELECT track_id, os_id, level, points, solved_at, runtime, section FROM solves"
        params: tuple[Any, ...] = ()
        if track_id is not None:
            query += " WHERE track_id = ?"
            params = (validate_identifier(track_id, "track_id"),)
        query += " ORDER BY track_id, os_id, level"
        with self._session() as conn:
            rows = []
            for row in conn.execute(query, params).fetchall():
                item = dict(row)
                item["os_id"] = normalize_os_id(str(item["os_id"]))
                rows.append(item)
            return rows

    def total_score(self) -> int:
        """Return total points accumulated across all solves."""
        with self._session() as conn:
            row = conn.execute("SELECT COALESCE(SUM(points), 0) AS total FROM solves").fetchone()
            return int(row["total"]) if row else 0

    def upsert_instance(self, record: dict[str, Any]) -> None:
        """Insert or update a VM or container instance runtime record."""
        clean_track = validate_identifier(record["track_id"], "track_id")
        clean_os = normalize_os_id(validate_identifier(record["os_id"], "os_id"))
        role = validate_identifier(str(record.get("role", "target")), "role")
        runtime = validate_identifier(str(record.get("runtime", "qemu")), "runtime")
        host_os = str(record.get("host_os", "unknown"))
        ssh_command = str(record.get("ssh_command", ""))
        console_command = str(record.get("console_command", ""))
        instance_id = _make_instance_id(role, runtime, clean_track, clean_os)
        ports_json = json.dumps(record.get("ports", {}), sort_keys=True)
        with self._session() as conn:
            conn.execute(
                """
                INSERT INTO instances (
                    instance_id, track_id, os_id, pid, status,
                    overlay_path, seed_path, ports_json, serial_sock, monitor_sock, started_at,
                    role, runtime, host_os, ssh_command, console_command
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(instance_id) DO UPDATE SET
                    pid=excluded.pid, status=excluded.status, overlay_path=excluded.overlay_path,
                    seed_path=excluded.seed_path, ports_json=excluded.ports_json,
                    serial_sock=excluded.serial_sock, monitor_sock=excluded.monitor_sock,
                    started_at=excluded.started_at, role=excluded.role, runtime=excluded.runtime,
                    host_os=excluded.host_os, ssh_command=excluded.ssh_command,
                    console_command=excluded.console_command
                """,
                (
                    instance_id,
                    clean_track,
                    clean_os,
                    record.get("pid"),
                    str(record.get("status", "stopped")),
                    str(record.get("overlay_path", "")),
                    str(record.get("seed_path", "")),
                    ports_json,
                    str(record.get("serial_sock", "")),
                    str(record.get("monitor_sock", "")),
                    str(record.get("started_at") or _utc_now()),
                    role,
                    runtime,
                    host_os,
                    ssh_command,
                    console_command,
                ),
            )

    def get_instance(
        self,
        track_id: str,
        os_id: str,
        role: str = "target",
        runtime: str | None = None,
    ) -> dict[str, Any] | None:
        """Fetch a single instance record by track, OS, role, and optional runtime."""
        clean_track = validate_identifier(track_id, "track_id")
        clean_os = normalize_os_id(validate_identifier(os_id, "os_id"))
        clean_role = validate_identifier(role, "role")
        with self._session() as conn:
            if runtime is not None:
                clean_runtime = validate_identifier(runtime, "runtime")
                instance_id = _make_instance_id(clean_role, clean_runtime, clean_track, clean_os)
                row = conn.execute(
                    "SELECT * FROM instances WHERE instance_id = ?",
                    (instance_id,),
                ).fetchone()
            else:
                row = conn.execute(
                    """
                    SELECT * FROM instances
                    WHERE track_id = ? AND (os_id = ? OR os_id = ?) AND role = ?
                    ORDER BY started_at DESC LIMIT 1
                    """,
                    (clean_track, clean_os, "debian64" if clean_os == "debian" else clean_os, clean_role),
                ).fetchone()
            return self._decode_instance(row) if row else None

    def get_attackbox_instance(self) -> dict[str, Any] | None:
        """Return the most recently updated AttackBox instance, if any."""
        with self._session() as conn:
            row = conn.execute(
                "SELECT * FROM instances WHERE role = 'attackbox' ORDER BY started_at DESC LIMIT 1"
            ).fetchone()
            return self._decode_instance(row) if row else None

    def list_instances(self, role: str | None = None) -> list[dict[str, Any]]:
        """List tracked VM and container instances, optionally filtered by role."""
        with self._session() as conn:
            if role is not None:
                clean_role = validate_identifier(role, "role")
                rows = conn.execute(
                    "SELECT * FROM instances WHERE role = ? ORDER BY instance_id",
                    (clean_role,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM instances ORDER BY instance_id").fetchall()
            return [self._decode_instance(r) for r in rows]

    def delete_instance(
        self,
        track_id: str,
        os_id: str,
        role: str = "target",
        runtime: str = "qemu",
    ) -> None:
        """Delete a tracked instance record."""
        instance_id = _make_instance_id(role, runtime, track_id, os_id)
        with self._session() as conn:
            conn.execute("DELETE FROM instances WHERE instance_id = ?", (instance_id,))

    def reconcile_stale_pids(self) -> list[str]:
        """Mark running instances with dead PIDs as stopped and return their IDs."""
        reconciled: list[str] = []
        with self._session() as conn:
            rows = conn.execute(
                "SELECT instance_id, pid FROM instances WHERE status = 'running' AND pid IS NOT NULL"
            ).fetchall()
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
        with self._session() as conn:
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

    def record_os_health(
        self,
        os_id: str,
        status: str,
        reason: str = "",
        detail: str = "",
    ) -> dict[str, Any]:
        """Persist the latest health state ('ok', 'error', 'unsupported_isa') for an OS."""
        clean_os = normalize_os_id(validate_identifier(os_id, "os_id"))
        clean_status = status.strip().lower()
        if clean_status not in VALID_OS_HEALTH_STATUSES:
            raise ValueError(f"Unsupported os_health status: {status!r}")
        now = _utc_now()
        clean_reason = str(reason or "").strip()
        clean_detail = str(detail or "").strip()
        with self._session() as conn:
            conn.execute(
                """
                INSERT INTO os_health (os_id, status, reason, detail, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(os_id) DO UPDATE SET
                    status=excluded.status,
                    reason=excluded.reason,
                    detail=excluded.detail,
                    updated_at=excluded.updated_at
                """,
                (clean_os, clean_status, clean_reason, clean_detail, now),
            )
        return {
            "os_id": clean_os,
            "status": clean_status,
            "reason": clean_reason,
            "detail": clean_detail,
            "updated_at": now,
        }

    def get_os_health(self, os_id: str | None = None) -> dict[str, Any]:
        """Return saved os_health entries keyed by os_id, or a single entry dict if os_id is given."""
        with self._session() as conn:
            if os_id is not None:
                clean_os = normalize_os_id(validate_identifier(os_id, "os_id"))
                row = conn.execute(
                    "SELECT os_id, status, reason, detail, updated_at FROM os_health WHERE os_id = ?",
                    (clean_os,),
                ).fetchone()
                return dict(row) if row else {}
            rows = conn.execute(
                "SELECT os_id, status, reason, detail, updated_at FROM os_health ORDER BY os_id"
            ).fetchall()
            return {normalize_os_id(str(row["os_id"])): dict(row) for row in rows}

    @staticmethod
    def _decode_instance(row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        item["os_id"] = normalize_os_id(str(item["os_id"]))
        item["ports"] = json.loads(item.pop("ports_json", "{}"))
        return item
