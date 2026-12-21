"""Tests for the hardened loopback-only PolyCTF Web UI server and JSON API."""

from __future__ import annotations

import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path

from polyctf.core.engine import PolyCTFEngine
from polyctf.core.flags import derive_flag
from polyctf.core.security import PolyCTFSecurityError
from polyctf.web.server import create_web_server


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


if __name__ == "__main__":
    unittest.main()
