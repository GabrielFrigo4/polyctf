"""Antifragile tests for Etapa 7.2C: smoke test, shutdown CSRF/token, port 7331, difficulty/focus, challenges."""

from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from polyctf import __version__
from polyctf.core.engine import PolyCTFEngine
from polyctf.web.server import DEFAULT_WEB_PORT, create_web_server


class TestEtapa72C(unittest.TestCase):
    """Verify new Etapa 7.2C backend contracts, challenges, and daemon-safe endpoints."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.engine = PolyCTFEngine(data_dir=Path(self._tmp.name))
        self.server = create_web_server(engine=self.engine, port=0)
        self.port = self.server.bound_port
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self._thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self._tmp.cleanup()

    def _req(self, path: str, method: str = "GET", body: dict | None = None, headers: dict | None = None):
        url = f"http://127.0.0.1:{self.port}{path}"
        hdrs = dict(headers or {})
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/json")
        req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8"))

    def test_version_and_default_port(self) -> None:
        self.assertEqual(__version__, (Path(__file__).resolve().parents[1] / "VERSION").read_text(encoding="utf-8").strip())
        self.assertEqual(DEFAULT_WEB_PORT, 7331)

    def test_health_endpoint(self) -> None:
        status, data = self._req("/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(data["ok"])
        self.assertEqual(data["app"], "polyctf")
        self.assertEqual(data["port"], self.port)

    def test_doctor_smoke_endpoint(self) -> None:
        status, data = self._req(
            "/api/doctor/smoke",
            method="POST",
            body={},
            headers={"X-PolyCTF-Request": "1"},
        )
        self.assertEqual(status, 200)
        self.assertIn("checks", data)
        ids = {c["id"] for c in data["checks"]}
        self.assertTrue({"python", "state_dir", "loopback", "vm_driver", "accel"}.issubset(ids))

    def test_shutdown_rejects_missing_or_wrong_token(self) -> None:
        st1, _ = self._req("/api/shutdown", method="POST", body={}, headers={"X-PolyCTF-Request": "1"})
        self.assertEqual(st1, 403)
        st2, _ = self._req(
            "/api/shutdown",
            method="POST",
            body={},
            headers={"X-PolyCTF-Request": "1", "X-PolyCTF-Shutdown-Token": "wrong"},
        )
        self.assertEqual(st2, 403)

    def test_index_injects_shutdown_token_and_port_meta(self) -> None:
        url = f"http://127.0.0.1:{self.port}/"
        with urllib.request.urlopen(url, timeout=5) as resp:
            html = resp.read().decode("utf-8")
            self.assertEqual(resp.headers.get("Cache-Control"), "no-store")
        self.assertIn(f'content="{self.server.shutdown_token}"', html)
        self.assertIn(f'content="{self.port}"', html)

    def test_five_challenges_with_difficulty_focus_and_verifiers(self) -> None:
        status, data = self._req("/api/tracks?mode=challenge")
        self.assertEqual(status, 200)
        tracks = {t["id"]: t for t in data["tracks"]}
        expected = {
            "ledgermind",
            "badgeforge",
            "vaultscope",
            "daemonwatch",
            "kernellock",
        }
        self.assertTrue(expected.issubset(tracks.keys()))
        for tid in expected:
            self.assertIn(tracks[tid]["difficulty"], ("easy", "medium", "hard"))
            self.assertTrue(len(tracks[tid]["focus"]) >= 1)
            res = self.engine.verify_track(tid, builtin_only=True)
            self.assertTrue(res["passed"], f"Verifier failed for {tid}: {res}")

    def test_filter_by_difficulty_and_focus(self) -> None:
        st, data = self._req("/api/tracks?mode=challenge&difficulty=hard&focus=binary")
        self.assertEqual(st, 200)
        ids = [t["id"] for t in data["tracks"]]
        self.assertEqual(sorted(ids), ["elfaudit", "kernellock"])


if __name__ == "__main__":
    unittest.main()
