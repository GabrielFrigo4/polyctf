"""Tests for SQLite state persistence and stale PID reconciliation."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from polyctf.core.state import StateStore


class TestStateStore(unittest.TestCase):
    """Verify idempotent solves, scoring, and VM instance persistence."""

    def test_record_solve_idempotency_and_score(self) -> None:
        """Duplicate solves do not double-count points."""
        with tempfile.TemporaryDirectory() as tmp:
            store = StateStore(Path(tmp) / "state.db")
            self.assertTrue(store.record_solve("pilot-01", "debian", 1, 100))
            self.assertFalse(store.record_solve("pilot-01", "debian", 1, 100))
            self.assertTrue(store.record_solve("pilot-01", "openbsd", 1, 100))
            self.assertEqual(store.total_score(), 200)
            self.assertEqual(len(store.get_solves("pilot-01")), 2)

    def test_instance_crud_and_stale_pid_reconciliation(self) -> None:
        """Dead running PIDs are reconciled to stopped without crashing."""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            store = StateStore(base / "state.db")
            store.upsert_instance(
                {
                    "track_id": "pilot-01",
                    "os_id": "freebsd",
                    "pid": 999999,
                    "status": "running",
                    "overlay_path": str(base / "overlay.qcow2"),
                    "seed_path": str(base / "seed.iso"),
                    "ports": {"22": 22222, "8081": 28081},
                    "serial_sock": str(base / "s.sock"),
                    "monitor_sock": str(base / "m.sock"),
                }
            )
            fetched = store.get_instance("pilot-01", "freebsd")
            self.assertIsNotNone(fetched)
            self.assertEqual(fetched["ports"]["22"], 22222)

            reconciled = store.reconcile_stale_pids()
            self.assertEqual(reconciled, ["target:qemu:pilot-01:freebsd"])
            after = store.get_instance("pilot-01", "freebsd")
            self.assertEqual(after["status"], "stopped")
            self.assertIsNone(after["pid"])

            store.delete_instance("pilot-01", "freebsd")
            self.assertIsNone(store.get_instance("pilot-01", "freebsd"))


if __name__ == "__main__":
    unittest.main()
