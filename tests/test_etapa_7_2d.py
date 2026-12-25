from __future__ import annotations

import json
import os
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

from polyctf.core.engine import PolyCTFEngine
from polyctf.core.hypervisor import detect_host_accel
from polyctf.web.server import create_web_server


class TestEtapa72D(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.repo_root = Path(__file__).resolve().parent.parent
        cls.engine = PolyCTFEngine(cls.repo_root)
        cls.srv = create_web_server(cls.engine, port=0)
        cls.port = cls.srv.server_address[1]
        cls.thread = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.srv.shutdown()
        cls.srv.server_close()

    def _get_json(self, path: str) -> tuple[int, dict]:
        url = f"http://127.0.0.1:{self.port}{path}"
        try:
            with urllib.request.urlopen(url, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8"))

    def test_academy_articles_m0_to_m5_and_reject_invalid(self) -> None:
        for art_id in ("m0", "m1", "m2", "m3", "m4", "m5"):
            code, data = self._get_json(f"/api/academy/article/{art_id}")
            self.assertEqual(code, 200, f"Expected 200 for {art_id}")
            self.assertEqual(data["id"], art_id)
            self.assertIn("# ", data["content"])
        code_bad, _ = self._get_json("/api/academy/article/m9")
        self.assertEqual(code_bad, 404)

    def test_all_eight_oneshot_challenges_verify(self) -> None:
        expected = {
            "oneshot-badgeforge",
            "oneshot-cookiejar",
            "oneshot-daemonwatch",
            "oneshot-elfaudit",
            "oneshot-kernellock",
            "oneshot-ledgermind",
            "oneshot-proxyrelay",
            "oneshot-vaultscope",
        }
        code, data = self._get_json("/api/tracks?mode=oneshot")
        self.assertEqual(code, 200)
        ids = {t["id"] for t in data["tracks"]}
        self.assertTrue(expected.issubset(ids), f"Missing oneshots: {expected - ids}")
        for tid in ("oneshot-cookiejar", "oneshot-proxyrelay", "oneshot-elfaudit"):
            res = self.engine.verify_track(tid, builtin_only=True)
            self.assertTrue(res["passed"], f"Verifier failed for {tid}: {res}")

    def test_all_tracks_have_explicit_difficulty_and_focus(self) -> None:
        tracks = self.engine.list_tracks()
        self.assertGreaterEqual(len(tracks), 22)
        for t in tracks:
            self.assertIn(t.difficulty, ("sandbox", "tutorial", "easy", "medium", "hard"), t.track_id)
            self.assertGreaterEqual(len(t.focus), 1, f"Track missing focus tags: {t.track_id}")

    def test_windows_whpx_only_no_tcg_fallback(self) -> None:
        with (
            mock.patch("polyctf.core.hypervisor.sys.platform", "win32"),
            mock.patch("polyctf.core.hypervisor.platform.machine", return_value="AMD64"),
            mock.patch("polyctf.core.hypervisor._probe_qemu_accels", return_value={"whpx", "tcg"}),
        ):
            accel, cpu = detect_host_accel()
            self.assertEqual(accel, "whpx,kernel-irqchip=off")
            self.assertEqual(cpu, "max")
        with (
            mock.patch("polyctf.core.hypervisor.sys.platform", "win32"),
            mock.patch("polyctf.core.hypervisor.platform.machine", return_value="AMD64"),
            mock.patch("polyctf.core.hypervisor._probe_qemu_accels", return_value={"tcg"}),
        ):
            accel, cpu = detect_host_accel()
            self.assertEqual(accel, "unavailable")
            self.assertEqual(cpu, "none")


if __name__ == "__main__":
    unittest.main()
