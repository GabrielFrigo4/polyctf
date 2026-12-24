"""Tests for the optional loopback HQ operator running without any Ollama install."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from polyctf.core import hq_operator
from polyctf.core.engine import PolyCTFEngine
from polyctf.core.security import PolyCTFSecurityError

TAGS_OK = {"models": [{"name": "gemma4:e4b"}]}


class TestHQOperator(unittest.TestCase):
    """Verify probe states, caching, chat payload, loopback guard, and anti-spoiler filters."""

    def setUp(self) -> None:
        hq_operator.reset_cache()
        self.addCleanup(hq_operator.reset_cache)

    def test_probe_offline_missing_model_and_online(self) -> None:
        """Offline and model-missing yield available=False without raising; online yields True."""
        with mock.patch.object(hq_operator, "_http_json", side_effect=OSError("refused")):
            off = hq_operator.hq_status(force=True)
        self.assertFalse(off["available"])
        with mock.patch.object(hq_operator, "_http_json", return_value={"models": [{"name": "other:1b"}]}):
            missing = hq_operator.hq_status(force=True)
        self.assertFalse(missing["available"])
        self.assertEqual(missing["reason"], "model-missing")
        with mock.patch.object(hq_operator, "_http_json", return_value=TAGS_OK) as call:
            on = hq_operator.hq_status(force=True)
        self.assertTrue(on["available"])
        self.assertEqual(call.call_args.args[0], "GET")
        self.assertEqual(call.call_args.args[3], 1.5)

    def test_status_cache_expires_after_thirty_seconds(self) -> None:
        """Repeated probes within 30s hit the cache; later ones re-probe."""
        clock = [100.0]
        with (
            mock.patch.object(hq_operator.time, "monotonic", side_effect=lambda: clock[0]),
            mock.patch.object(hq_operator, "_http_json", return_value=TAGS_OK) as call,
        ):
            hq_operator.hq_status()
            clock[0] = 129.0
            hq_operator.hq_status()
            self.assertEqual(call.call_count, 1)
            clock[0] = 131.0
            hq_operator.hq_status()
            self.assertEqual(call.call_count, 2)

    def test_non_loopback_and_non_http_urls_rejected(self) -> None:
        """Remote hosts and https schemes are refused and reported as unavailable."""
        for bad in ("http://example.com:11434", "http://10.0.0.5:11434", "https://127.0.0.1:11434"):
            with mock.patch.dict(os.environ, {"POLYCTF_HQ_URL": bad}):
                with self.assertRaises(PolyCTFSecurityError):
                    hq_operator.hq_url()
                with mock.patch.object(hq_operator, "_http_json") as call:
                    status = hq_operator.hq_status(force=True)
                self.assertFalse(status["available"])
                call.assert_not_called()

    def test_ask_payload_and_output_redaction(self) -> None:
        """The chat payload disables thinking, bounds tokens, and redacts flags in input and output."""
        calls: list[tuple] = []

        def fake(method, url, payload, timeout):
            calls.append((method, url, payload))
            if url.endswith("/api/tags"):
                return TAGS_OK
            return {"message": {"content": "Try LEDGER{abc} or POLYCTF{x} or SUNFLAG{z} now"}}

        with tempfile.TemporaryDirectory() as tmp:
            eng = PolyCTFEngine(data_dir=Path(tmp))
            with mock.patch.object(hq_operator, "_http_json", side_effect=fake):
                res = hq_operator.hq_ask(eng, "oneshot-ledgermind", "me ajude POLYCTF{leak}", "debian", 1)
        self.assertTrue(res["ok"])
        self.assertNotIn("LEDGER{", res["answer"])
        self.assertNotIn("POLYCTF{", res["answer"])
        self.assertIn("[REDACTED]", res["answer"])
        method, url, payload = calls[-1]
        self.assertEqual((method, url.rsplit("/", 2)[-2:]), ("POST", ["api", "chat"]))
        self.assertIs(payload["think"], False)
        self.assertIs(payload["stream"], False)
        self.assertEqual(payload["keep_alive"], "2m")
        self.assertEqual(payload["options"], {"num_predict": 256, "temperature": 0.4})
        user_msg = payload["messages"][-1]["content"]
        self.assertNotIn("POLYCTF{leak}", user_msg)
        self.assertNotIn("LEDGER{", user_msg)

    def test_context_never_reads_spoiler_sources(self) -> None:
        """Context building only uses engine summary/briefing/dossier/almanac accessors."""
        with tempfile.TemporaryDirectory() as tmp:
            eng = PolyCTFEngine(data_dir=Path(tmp))
            track = eng.get_track("oneshot-ledgermind")
            writeup = (track.root_dir / "writeup.md").read_text(encoding="utf-8")
            with mock.patch.object(eng, "get_writeup", side_effect=AssertionError("spoiler")):
                ctx = hq_operator._build_context(eng, track, 1)
        self.assertIn(track.summary[:20], ctx)
        marker = next((ln for ln in writeup.splitlines() if len(ln) > 40), None)
        if marker:
            self.assertNotIn(marker, ctx)

    def test_ask_offline_never_raises(self) -> None:
        """An offline HQ returns ok=False so gameplay is never blocked."""
        with tempfile.TemporaryDirectory() as tmp:
            eng = PolyCTFEngine(data_dir=Path(tmp))
            with mock.patch.object(hq_operator, "_http_json", side_effect=OSError("down")):
                res = hq_operator.hq_ask(eng, "pilot-01", "dica?")
        self.assertFalse(res["ok"])


if __name__ == "__main__":
    unittest.main()
