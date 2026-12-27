"""Tests for the hardened loopback-only PolyCTF Web UI server and JSON API."""

from __future__ import annotations

import http.client
import json
import shutil
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from polyctf.core import hq_operator
from polyctf.core.engine import PolyCTFEngine
from polyctf.core.flags import derive_flag
from polyctf.core.security import PolyCTFSecurityError
from polyctf.core.tracks import builtin_tracks_dir
from polyctf.web.server import STATIC_FILES, create_web_server


class TestWebAPI(unittest.TestCase):
    """Exercise security headers, CSRF/Host guards, and JSON endpoints on 127.0.0.1."""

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

    def _request(
        self,
        method: str,
        path: str,
        body: dict | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int, dict[str, str], bytes]:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        req_headers = dict(headers or {})
        raw = b""
        if body is not None:
            raw = json.dumps(body).encode("utf-8")
            req_headers.setdefault("Content-Type", "application/json")
        conn.request(method, path, body=raw if body is not None else None, headers=req_headers)
        resp = conn.getresponse()
        data = resp.read()
        hdrs = {k.lower(): v for k, v in resp.getheaders()}
        conn.close()
        return (resp.status, hdrs, data)

    def test_refuses_non_loopback_server_bind(self) -> None:
        """Creating a web server on 0.0.0.0 raises PolyCTFSecurityError."""
        with self.assertRaises(PolyCTFSecurityError):
            create_web_server(engine=self.engine, port=0, bind_host="0.0.0.0")

    def test_security_headers_and_static_assets(self) -> None:
        """Index HTML and JS return CSP, frame-ancestors, nosniff, and X-Frame-Options."""
        status, hdrs, body = self._request("GET", "/")
        self.assertEqual(status, 200)
        csp = hdrs.get("content-security-policy", "")
        self.assertIn("default-src 'none'", csp)
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertEqual(hdrs.get("x-content-type-options"), "nosniff")
        self.assertEqual(hdrs.get("x-frame-options"), "DENY")
        self.assertIn(b"PolyCTF", body)
        js_status, _, js_body = self._request("GET", "/app.js")
        self.assertEqual(js_status, 200)
        self.assertNotIn(b"innerHTML", js_body)

    def test_host_header_and_csrf_guards(self) -> None:
        """Evil Host headers and POST without X-PolyCTF-Request or bad Origin are blocked."""
        status, _, _ = self._request("GET", "/api/doctor", headers={"Host": "evil.example:8787"})
        self.assertEqual(status, 403)
        post_no_hdr, _, _ = self._request("POST", "/api/vm/down", body={"track_id": "pilot-01", "os_id": "debian"})
        self.assertEqual(post_no_hdr, 403)
        post_bad_origin, _, _ = self._request(
            "POST",
            "/api/vm/down",
            body={"track_id": "pilot-01", "os_id": "debian"},
            headers={"X-PolyCTF-Request": "1", "Origin": "https://evil.example"},
        )
        self.assertEqual(post_bad_origin, 403)

    def test_catalog_compare_attackbox_and_missing_track(self) -> None:
        """Verify catalog, compare, attackbox endpoints and 404 on unknown track."""
        missing_status, _, _ = self._request("GET", "/api/tracks/does-not-exist")
        self.assertEqual(missing_status, 404)

        cat_status, _, cat_raw = self._request("GET", "/api/catalog")
        self.assertEqual(cat_status, 200)
        cat = json.loads(cat_raw)
        self.assertIn("vm_oses", cat)

        cmp_status, _, cmp_raw = self._request("GET", "/api/compare/pilot-01")
        self.assertEqual(cmp_status, 200)
        self.assertEqual(json.loads(cmp_raw)["track_id"], "pilot-01")

        ab_status, _, ab_raw = self._request(
            "POST",
            "/api/attackbox/up",
            body={"os_id": "debian", "mode": "vm", "dry_run": True},
            headers={"X-PolyCTF-Request": "1"},
        )
        self.assertEqual(ab_status, 200)
        self.assertIn("os_id", json.loads(ab_raw))

    def test_vm_dry_run_and_flag_submission_flow(self) -> None:
        """End-to-end API flow for tracks, dry-run VM up/down, and dynamic flag submit."""
        status, _, raw = self._request("GET", "/api/tracks")
        self.assertEqual(status, 200)
        tracks_data = json.loads(raw)
        self.assertTrue(any(t["id"] == "pilot-01" for t in tracks_data["tracks"]))

        from unittest import mock

        with mock.patch("sys.platform", "linux"):
            up_status, _, up_raw = self._request(
                "POST",
                "/api/vm/up",
                body={"track_id": "pilot-01", "os_id": "openbsd", "dry_run": True},
                headers={"X-PolyCTF-Request": "1"},
            )
        self.assertEqual(up_status, 200)
        up_data = json.loads(up_raw)
        self.assertEqual(up_data["status"], "dry-run")
        self.assertIn("restrict=on", " ".join(up_data["qemu_cmd"]))

        flag = derive_flag("pilot-01", "openbsd", 1, self.engine.secret)
        sub_status, _, sub_raw = self._request(
            "POST",
            "/api/flags/submit",
            body={"track_id": "pilot-01", "os_id": "openbsd", "level": 1, "flag": flag},
            headers={"X-PolyCTF-Request": "1"},
        )
        self.assertEqual(sub_status, 200)
        sub_data = json.loads(sub_raw)
        self.assertTrue(sub_data["valid"])
        self.assertEqual(sub_data["total_score"], 100)

    def test_all_static_files_served_with_strict_csp_and_no_unsafe_sinks(self) -> None:
        """Every registered asset returns 200, strict CSP, and contains no forbidden constructs."""
        forbidden = (b"innerHTML", b"outerHTML", b"insertAdjacentHTML", b"document.write", b"eval(", b"new Function")
        for name in sorted(STATIC_FILES):
            status, hdrs, body = self._request("GET", f"/{name}")
            self.assertEqual(status, 200, name)
            csp = hdrs.get("content-security-policy", "")
            self.assertIn("script-src 'self'", csp)
            self.assertIn("style-src 'self'", csp)
            self.assertIn("connect-src 'self'", csp)
            for token in forbidden:
                self.assertNotIn(token, body, f"{name} contains {token!r}")
            if name.endswith((".js", ".html")):
                self.assertNotIn(b"onclick=", body, name)
                self.assertNotIn(b'style="', body, name)
            if name.endswith(".js"):
                self.assertLessEqual(body.count(b"\n"), 240, f"{name} exceeds 240 lines")
        _, _, index = self._request("GET", "/")
        self.assertNotIn(b"hints-box", index)
        self.assertNotIn(b"<script>", index)

    def test_challenge_dossier_almanac_and_leaks_endpoints(self) -> None:
        """Challenge filter, dossier, almanac volume, leak JSON/SHA-256, icons, and cover respond."""
        status, _, raw = self._request("GET", "/api/tracks?mode=challenge")
        self.assertEqual(status, 200)
        ids = [t["id"] for t in json.loads(raw)["tracks"]]
        self.assertIn("ledgermind", ids)
        self.assertNotIn("pilot-01", ids)
        self.assertEqual(self._request("GET", "/api/dossier/ledgermind")[0], 200)
        self.assertEqual(self._request("GET", "/api/almanac/pilot-01")[0], 200)
        self.assertEqual(self._request("GET", "/api/almanac/ledgermind?volume=none-x")[0] in (200, 400, 404), True)
        track = self.engine.get_track("ledgermind")
        leaks = sorted(p.name for p in (track.root_dir / "leaks").iterdir() if p.is_file())
        self.assertTrue(leaks)
        status, hdrs, raw_blob = self._request("GET", f"/api/leaks/ledgermind/{leaks[0]}")
        self.assertEqual(status, 200)
        self.assertIn("attachment", hdrs.get("content-disposition", ""))
        raw_sha = hdrs.get("x-polyctf-sha256", "")
        self.assertEqual(len(raw_sha), 64)
        jstatus, _, jraw = self._request("GET", f"/api/leaks/ledgermind/{leaks[0]}?format=json")
        self.assertEqual(jstatus, 200)
        jdata = json.loads(jraw)
        self.assertEqual(jdata["sha256"], raw_sha)
        self.assertEqual(jdata["size"], len(raw_blob))
        self.assertIn("content", jdata)
        self.assertEqual(jdata["download_url"], f"/api/leaks/ledgermind/{leaks[0]}")
        icon_st, icon_hdrs, icon_body = self._request("GET", "/os_icons/freebsd.svg")
        self.assertEqual(icon_st, 200)
        self.assertIn("image/svg+xml", icon_hdrs.get("content-type", ""))
        self.assertIn(b"<svg", icon_body)
        cov_st, cov_hdrs, cov_body = self._request("GET", "/api/tracks/pilot-01/cover.svg")
        self.assertEqual(cov_st, 200)
        self.assertIn("image/svg+xml", cov_hdrs.get("content-type", ""))
        self.assertIn(b"<svg", cov_body)

    def test_verify_allowlist_forbids_imported_tracks(self) -> None:
        """Verify returns 200 for built-in tracks and 403 for tracks outside the built-in tree."""
        ok_status, _, _ = self._request(
            "POST", "/api/tracks/pilot-01/verify", body={}, headers={"X-PolyCTF-Request": "1"}
        )
        self.assertEqual(ok_status, 200)
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "imp-01"
            shutil.copytree(builtin_tracks_dir() / "pilot-01", src)
            toml = src / "track.toml"
            toml.write_text(toml.read_text(encoding="utf-8").replace('"pilot-01"', '"imp-01"'), encoding="utf-8")
            eng = PolyCTFEngine(data_dir=Path(tmp) / "data", extra_track_dirs=[Path(tmp)])
            srv = create_web_server(engine=eng, port=0)
            thread = threading.Thread(target=srv.serve_forever, daemon=True)
            thread.start()
            try:
                conn = http.client.HTTPConnection("127.0.0.1", srv.bound_port, timeout=10)
                conn.request(
                    "POST", "/api/tracks/imp-01/verify", body=b"{}", headers={"X-PolyCTF-Request": "1"}
                )
                resp = conn.getresponse()
                resp.read()
                conn.close()
                self.assertEqual(resp.status, 403)
            finally:
                srv.shutdown()
                srv.server_close()
                thread.join(timeout=2)

    def test_hq_status_and_ask_proxy(self) -> None:
        """HQ endpoints degrade gracefully offline and enforce CSRF on ask."""
        hq_operator.reset_cache()
        with mock.patch.object(hq_operator, "_http_json", side_effect=OSError("down")):
            status, _, raw = self._request("GET", "/api/hq/status")
            self.assertEqual(status, 200)
            self.assertFalse(json.loads(raw)["available"])
            no_csrf, _, _ = self._request("POST", "/api/hq/ask", body={"track_id": "pilot-01", "question": "x"})
            self.assertEqual(no_csrf, 403)
            ok, _, raw = self._request(
                "POST",
                "/api/hq/ask",
                body={"track_id": "pilot-01", "question": "dica?"},
                headers={"X-PolyCTF-Request": "1"},
            )
        self.assertEqual(ok, 200)
        self.assertFalse(json.loads(raw)["ok"])
        hq_operator.reset_cache()


if __name__ == "__main__":
    unittest.main()
