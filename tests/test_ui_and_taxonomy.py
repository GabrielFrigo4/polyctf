"""Tests for unified taxonomy across all 25 tracks, diagnostic export, package upload, and Web UI integrity."""

from __future__ import annotations

import base64
import http.client
import io
import json
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path

from polyctf.core.catalog import INFRA_TAXONOMY
from polyctf.core.engine import PolyCTFEngine
from polyctf.core.tracks import (
    VALID_CONTENT_CLASSES,
    VALID_CRAFT,
    VALID_DIFFICULTIES,
    VALID_FOCUS_TAGS,
    VALID_HOSTING,
    VALID_LIFECYCLE,
    discover_tracks,
)
from polyctf.web.server import STATIC_DIR, create_web_server

REPO_ROOT = Path(__file__).resolve().parents[1]
DIFF_ORDER = {"sandbox": 0, "tutorial": 1, "easy": 2, "medium": 3, "hard": 4}


class TestTaxonomyAndTracks(unittest.TestCase):
    """Validate metadata completeness and canonical ordering across all 25 built-in tracks."""

    def test_all_25_tracks_have_complete_taxonomy_and_summary(self) -> None:
        tracks = discover_tracks()
        self.assertEqual(len(tracks), 31)
        for tid, spec in tracks.items():
            self.assertTrue(spec.summary.strip(), f"{tid}: missing summary")
            self.assertIn(spec.difficulty, VALID_DIFFICULTIES, f"{tid}: invalid difficulty")
            self.assertTrue(spec.focus, f"{tid}: empty focus")
            for tag in spec.focus:
                self.assertIn(tag, VALID_FOCUS_TAGS, f"{tid}: invalid focus tag {tag!r}")
            self.assertIn(spec.content_class, VALID_CONTENT_CLASSES, f"{tid}: invalid content_class")
            self.assertIn(spec.hosting, VALID_HOSTING, f"{tid}: missing/invalid infra.hosting")
            self.assertIn(spec.craft, VALID_CRAFT, f"{tid}: missing/invalid infra.craft")
            self.assertIn(spec.lifecycle, VALID_LIFECYCLE, f"{tid}: missing/invalid infra.lifecycle")

    def test_engine_list_tracks_canonical_difficulty_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            eng = PolyCTFEngine(data_dir=Path(tmp))
            for mode in (None, "track", "challenge"):
                tracks = eng.list_tracks(mode=mode)
                keys = [
                    (DIFF_ORDER.get(t.difficulty, 99), t.codename.lower(), t.track_id)
                    for t in tracks
                ]
                self.assertEqual(keys, sorted(keys), f"Out of order for mode={mode!r}")
                if tracks:
                    self.assertEqual(tracks[0].difficulty, "sandbox")

    def test_infra_taxonomy_pt_br_labels_are_clear(self) -> None:
        all_labels = {
            lbl
            for group in INFRA_TAXONOMY.values()
            for lbl in group.values()
        }
        for confusing in ("Pet", "Feito à mão", "Vibe-coded"):
            self.assertNotIn(confusing, all_labels)


class TestWebUIEndpointsAndIntegrity(unittest.TestCase):
    """Exercise /api/doctor/export, /api/packages/upload, Makefile, and static UI invariants."""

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
        self._thread.join(timeout=2)
        self._tmp.cleanup()

    def _req(
        self,
        method: str,
        path: str,
        body: dict | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, dict[str, str], bytes]:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        req_headers = dict(headers or {})
        raw = None
        if body is not None:
            raw = json.dumps(body).encode("utf-8")
            req_headers.setdefault("Content-Type", "application/json")
        conn.request(method, path, body=raw, headers=req_headers)
        resp = conn.getresponse()
        data = resp.read()
        hdrs = {k.lower(): v for k, v in resp.getheaders()}
        conn.close()
        return (resp.status, hdrs, data)

    def test_doctor_export_txt_and_json(self) -> None:
        st_txt, hdr_txt, raw_txt = self._req("GET", "/api/doctor/export?format=txt")
        self.assertEqual(st_txt, 200)
        self.assertIn("attachment", hdr_txt.get("content-disposition", ""))
        self.assertIn("polyctf-diagnostico.txt", hdr_txt.get("content-disposition", ""))
        text = raw_txt.decode("utf-8")
        self.assertIn("PolyCTF", text)
        self.assertIn("UTC", text)

        st_json, hdr_json, raw_json = self._req("GET", "/api/doctor/export?format=json")
        self.assertEqual(st_json, 200)
        self.assertIn("polyctf-diagnostico.json", hdr_json.get("content-disposition", ""))
        payload = json.loads(raw_json.decode("utf-8"))
        self.assertIn("version", payload)
        self.assertIn("timestamp", payload)
        self.assertIn("doctor", payload)

    def test_api_tracks_sorted_sandbox_first(self) -> None:
        st, _, raw = self._req("GET", "/api/tracks")
        self.assertEqual(st, 200)
        tracks = json.loads(raw.decode("utf-8"))["tracks"]
        self.assertEqual(len(tracks), 31)
        self.assertEqual(tracks[0]["difficulty"], "sandbox")

    def test_packages_upload_zip_and_folder_and_security(self) -> None:
        src_folder = discover_tracks()["sandbox-express"].root_dir
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            for name in ("track.toml", "intro.md", "dossier.md", "almanac.md", "writeup.md"):
                zf.write(src_folder / name, f"sandbox-express/{name}")
        b64_zip = base64.b64encode(buf.getvalue()).decode("ascii")

        st_no_csrf, _, _ = self._req(
            "POST",
            "/api/packages/upload",
            body={"filename": "pkg.polyctf.zip", "content_base64": b64_zip},
        )
        self.assertEqual(st_no_csrf, 403)

        st_ok, _, raw_ok = self._req(
            "POST",
            "/api/packages/upload",
            body={"filename": "pkg.polyctf.zip", "content_base64": b64_zip},
            headers={"X-PolyCTF-Request": "1"},
        )
        self.assertEqual(st_ok, 200)
        self.assertEqual(json.loads(raw_ok.decode("utf-8"))["track"]["id"], "sandbox-express")

        files = []
        for name in ("track.toml", "intro.md"):
            content = (src_folder / name).read_bytes()
            files.append({"path": f"sandbox-express/{name}", "content_base64": base64.b64encode(content).decode("ascii")})
        st_dir, _, raw_dir = self._req(
            "POST",
            "/api/packages/upload",
            body={"files": files},
            headers={"X-PolyCTF-Request": "1"},
        )
        self.assertEqual(st_dir, 200)
        self.assertEqual(json.loads(raw_dir.decode("utf-8"))["track"]["id"], "sandbox-express")

        st_bad, _, _ = self._req(
            "POST",
            "/api/packages/upload",
            body={"files": [{"path": "../escape.txt", "content_base64": base64.b64encode(b"x").decode("ascii")}]},
            headers={"X-PolyCTF-Request": "1"},
        )
        self.assertEqual(st_bad, 400)

        st_hook, _, _ = self._req(
            "POST",
            "/api/packages/upload",
            body={"files": [
                {"path": "pkg/track.toml", "content_base64": base64.b64encode((src_folder / "track.toml").read_bytes()).decode("ascii")},
                {"path": "pkg/install_host.sh", "content_base64": base64.b64encode(b"#!/bin/sh\n").decode("ascii")},
            ]},
            headers={"X-PolyCTF-Request": "1"},
        )
        self.assertEqual(st_hook, 400)

    def test_static_ui_integrity_and_makefile_targets(self) -> None:
        html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
        self.assertLess(html.index("/ui_ops_intel.js"), html.index("/ui_almanac.js"))

        glossary_js = (STATIC_DIR / "glossary_data.js").read_text(encoding="utf-8")
        self.assertIn("renderWithGlossary", glossary_js)

        for js_file in sorted(STATIC_DIR.glob("*.js")):
            text = js_file.read_text(encoding="utf-8")
            self.assertNotIn("innerHTML", text, f"{js_file.name}: forbidden innerHTML")

        makefile = (REPO_ROOT / "Makefile").read_text(encoding="utf-8")
        for target in ("play:", "web:", "status:", "stop:"):
            self.assertIn(target, makefile)
        self.assertIn("--status", makefile)
        self.assertIn("--stop", makefile)


if __name__ == "__main__":
    unittest.main()
