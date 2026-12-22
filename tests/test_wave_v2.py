"""Tests for PolyCTF v0.3.0 blueprint features and Wave-0 bug regressions."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
import urllib.request
from unittest.mock import patch
from pathlib import Path

from polyctf.core.attackbox import default_attackbox_plan
from polyctf.core.catalog import CONTAINER_PROFILES, HOST_SUPPORT_TIERS
from polyctf.core.engine import PolyCTFEngine
from polyctf.core.flags import derive_flag, verify_flag
from polyctf.web.server import create_web_server


class TestPolyCTFV2(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.engine = PolyCTFEngine(data_dir=Path(self._tmp.name))

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_host_support_tiers_and_illumos_not_experimental(self) -> None:
        self.assertEqual(HOST_SUPPORT_TIERS["class_1"], ("freebsd", "linux", "windows"))
        self.assertIn("illumos", HOST_SUPPORT_TIERS["class_2"])
        self.assertIn("macos", HOST_SUPPORT_TIERS["class_2"])
        self.assertFalse(CONTAINER_PROFILES["illumos"]["experimental"])

    def test_default_attackbox_container_first(self) -> None:
        self.assertEqual(default_attackbox_plan("linux"), ("container", "debian"))
        self.assertEqual(default_attackbox_plan("freebsd"), ("container", "devuan"))

    def test_diegetic_flag_prefix(self) -> None:
        secret = b"0123456789abcdef0123456789abcdef"
        flag = derive_flag("oneshot-ledgermind", "debian", 1, secret, prefix="LEDGER")
        self.assertTrue(flag.startswith("LEDGER{") and flag.endswith("}"))
        self.assertTrue(verify_flag(flag, "oneshot-ledgermind", "debian", 1, secret, prefix="LEDGER"))
        self.assertFalse(verify_flag(flag, "oneshot-ledgermind", "debian", 1, secret, prefix="POLYCTF"))

    def test_modes_dossier_almanac_and_verifiers(self) -> None:
        oneshots = [t.track_id for t in self.engine.list_tracks(mode="oneshot")]
        self.assertIn("oneshot-ledgermind", oneshots)
        tracks = [t.track_id for t in self.engine.list_tracks(mode="track")]
        self.assertIn("pilot-01", tracks)

        dossier = self.engine.get_dossier("oneshot-ledgermind")
        self.assertTrue(dossier["has_dossier"])
        self.assertIn("app_excerpt.py", dossier["leak_files"])

        almanac = self.engine.get_almanac("oneshot-ledgermind")
        self.assertTrue(almanac["has_almanac"])
        self.assertEqual(len(almanac["volumes"]), 2)

        res_p01 = self.engine.verify_track("pilot-01")
        self.assertTrue(res_p01["passed"], res_p01)
        res_lm = self.engine.verify_track("oneshot-ledgermind")
        self.assertTrue(res_lm["passed"], res_lm)

    def test_regression_attackbox_and_container_keys(self) -> None:
        ab = self.engine.attackbox_up("debian", mode="vm", dry_run=True)
        self.assertIn("debian@127.0.0.1", ab["ssh_command"])
        self.assertTrue(ab["console_command"])
        self.engine.attackbox_down()

        with patch("polyctf.core.engine.detect_container_host", return_value="linux"):
            ct = self.engine.up_vm("oneshot-ledgermind", "debian", runtime="incus", dry_run=True)
            self.assertEqual(ct["status"], "dry-run")
            down = self.engine.down_vm("oneshot-ledgermind", "debian", runtime="incus")
            self.assertEqual(down["track_id"], "oneshot-ledgermind")

    def test_web_api_dossier_almanac_leaks_and_mode_filter(self) -> None:
        srv = create_web_server(engine=self.engine, port=0)
        port = srv.bound_port
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/tracks?mode=oneshot", timeout=5) as r:
                data = json.loads(r.read().decode("utf-8"))
            self.assertEqual([x["id"] for x in data["tracks"]], ["oneshot-ledgermind"])

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/dossier/oneshot-ledgermind", timeout=5) as r:
                d = json.loads(r.read().decode("utf-8"))
            self.assertTrue(d["has_dossier"])

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/almanac/oneshot-ledgermind?volume=vol-2-http.md", timeout=5) as r:
                a = json.loads(r.read().decode("utf-8"))
            self.assertEqual(a["volume"], "vol-2-http.md")
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
