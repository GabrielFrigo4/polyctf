"""Tests for the PolyCTF command-line interface."""

from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from polyctf.cli import main
from polyctf.core.flags import derive_flag, load_or_create_secret


class TestCLI(unittest.TestCase):
    """Exercise all offline CLI commands against an isolated POLYCTF_HOME."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._prev_home = os.environ.get("POLYCTF_HOME")
        os.environ["POLYCTF_HOME"] = self._tmp.name

    def tearDown(self) -> None:
        if self._prev_home is None:
            os.environ.pop("POLYCTF_HOME", None)
        else:
            os.environ["POLYCTF_HOME"] = self._prev_home
        self._tmp.cleanup()

    def _run_cli(self, argv: list[str]) -> tuple[int, str]:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(argv)
        return (code, buf.getvalue())

    def test_doctor_and_track_commands(self) -> None:
        """doctor --json, track list, and track show succeed cleanly."""
        code, out = self._run_cli(["doctor", "--json"])
        self.assertEqual(code, 0)
        self.assertIn("accel", json.loads(out))

        code, out = self._run_cli(["track", "list"])
        self.assertEqual(code, 0)
        self.assertIn("pilot-01", out)

        code, out = self._run_cli(["track", "show", "pilot-01"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["id"], "pilot-01")

    def test_up_dry_run_submit_and_status_lifecycle(self) -> None:
        """Dry-run VM up, valid/invalid flag submit, status, reset, and down work end-to-end."""
        code, out = self._run_cli(["up", "pilot-01", "--os", "debian64", "--dry-run"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["status"], "dry-run")

        secret = load_or_create_secret(Path(self._tmp.name))
        good_flag = derive_flag("pilot-01", "debian64", 2, secret)
        code, out = self._run_cli(["submit", "pilot-01", "--os", "debian64", "--level", "2", good_flag])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)["valid"])

        bad_code, _ = self._run_cli(["submit", "pilot-01", "--os", "debian64", "--level", "2", "POLYCTF{wrong}"])
        self.assertEqual(bad_code, 1)

        code, out = self._run_cli(["status", "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["score"], 150)

        code, _ = self._run_cli(["reset", "pilot-01", "--os", "debian64", "--dry-run"])
        self.assertEqual(code, 0)
        code, _ = self._run_cli(["down", "pilot-01", "--os", "debian64"])
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
