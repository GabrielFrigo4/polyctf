"""Unit tests for IFUNC compat helpers, HTTPS/digest guards, Devuan mirrors, HEAD, and leak safety."""

from __future__ import annotations

import http.client
import tempfile
import threading
import types
import unittest
from pathlib import Path

from polyctf import _compat
from polyctf.core.engine import PolyCTFEngine
from polyctf.core.images import DEVUAN_MIRRORS, download_verified_https, resolve_devuan_mirror
from polyctf.core.security import PolyCTFSecurityError
from polyctf.core.tracks import load_track, read_track_leak
from polyctf.web.server import create_web_server


class TestCompatHelpers(unittest.TestCase):
    """Verify IFUNC-style runtime helpers in ``polyctf._compat``."""

    def test_copy_file_and_walk_dir(self) -> None:
        """Copy a file and traverse a directory tree returning Path tuples."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "src.txt"
            dst = root / "sub" / "dst.txt"
            dst.parent.mkdir()
            src.write_text("polyctf", encoding="utf-8")
            result = _compat.copy_file(src, dst)
            self.assertEqual(result, dst)
            self.assertEqual(dst.read_text(encoding="utf-8"), "polyctf")
            entries = list(_compat.walk_dir(root))
            self.assertTrue(any(p == root / "sub" and "dst.txt" in files for p, _dirs, files in entries))

    def test_safe_tar_filter_and_frozen_mapping(self) -> None:
        """Expose ``data_filter`` when present and return immutable mappings."""
        fake_mod = types.SimpleNamespace(data_filter=lambda m, p: m)
        self.assertIsNotNone(_compat.safe_tar_filter(fake_mod))
        self.assertIsNone(_compat.safe_tar_filter(types.SimpleNamespace()))
        frozen = _compat.frozen_mapping({"k": "v"})
        self.assertEqual(frozen["k"], "v")
        with self.assertRaises(TypeError):
            frozen["k"] = "x"  # type: ignore[index]


class TestImageSecurityAndDevuanMirror(unittest.TestCase):
    """Verify SEC-01, SEC-02, and PY-32 hardening in ``polyctf.core.images``."""

    def test_download_verified_https_enforces_allowed_hosts(self) -> None:
        """Reject initial URLs whose host is outside ``allowed_hosts``."""
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "img.qcow2"
            with self.assertRaises(PolyCTFSecurityError):
                download_verified_https(
                    "https://evil.example/img.qcow2",
                    dest,
                    "a" * 64,
                    algo="sha256",
                    allowed_hosts=frozenset({"deb.devuan.org"}),
                )

    def test_download_verified_https_validates_digest_and_algo(self) -> None:
        """Reject unsupported hash algorithms and wrong-length digests before network IO."""
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "img.qcow2"
            with self.assertRaises(PolyCTFSecurityError):
                download_verified_https(
                    "https://deb.devuan.org/merged/test",
                    dest,
                    "abcd",
                    algo="sha256",
                    allowed_hosts=frozenset({"deb.devuan.org"}),
                )
            with self.assertRaises(PolyCTFSecurityError):
                download_verified_https(
                    "https://deb.devuan.org/merged/test",
                    dest,
                    "a" * 32,
                    algo="md5",
                    allowed_hosts=frozenset({"deb.devuan.org"}),
                )

    def test_resolve_devuan_mirror_falls_back_to_pkgmaster(self) -> None:
        """Fall back to ``pkgmaster.devuan.org`` when primary Devuan mirror fails."""
        self.assertEqual(
            DEVUAN_MIRRORS,
            ("https://deb.devuan.org/merged", "https://pkgmaster.devuan.org/merged"),
        )
        seen: list[str] = []

        def fake_fetch(url: str) -> str:
            seen.append(url)
            if "deb.devuan.org" in url:
                raise OSError("primary down")
            return "Origin: Devuan"

        selected = resolve_devuan_mirror(fetcher=fake_fetch)
        self.assertEqual(selected, "https://pkgmaster.devuan.org/merged")
        self.assertEqual(len(seen), 2)

    def test_default_fetcher_checks_allowed_hosts(self) -> None:
        """Ensure initial request validation rejects off-allowlist hosts in ``_default_fetcher``."""
        from polyctf.core.images import _default_fetcher

        with self.assertRaises(PolyCTFSecurityError):
            _default_fetcher("https://untrusted.example/Release", frozenset({"deb.devuan.org"}))


class TestWebHeadAndLeakFilenameSafety(unittest.TestCase):
    """Verify E2E-03 ``do_HEAD`` and SEC-08 ``validate_safe_filename`` in leak reads."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.engine = PolyCTFEngine(data_dir=Path(self._tmp.name) / "data")
        self.server = create_web_server(engine=self.engine, port=0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self._tmp.cleanup()

    def test_do_head_matches_get_headers_without_body(self) -> None:
        """Return identical status, CSP, and Content-Length with empty body on HEAD."""
        for route in ("/", "/api/doctor", "/api/leaks/oneshot-ledgermind/schema.sql"):
            conn = http.client.HTTPConnection("127.0.0.1", self.server.bound_port, timeout=5)
            try:
                conn.request("GET", route)
                get_resp = conn.getresponse()
                get_body = get_resp.read()
                get_csp = get_resp.getheader("Content-Security-Policy")
                get_len = get_resp.getheader("Content-Length")

                conn.request("HEAD", route)
                head_resp = conn.getresponse()
                head_body = head_resp.read()
                self.assertEqual(head_resp.status, get_resp.status, route)
                self.assertEqual(head_resp.getheader("Content-Security-Policy"), get_csp, route)
                self.assertEqual(head_resp.getheader("Content-Length"), get_len, route)
                self.assertEqual(head_body, b"", route)
                self.assertGreater(len(get_body), 0, route)
            finally:
                conn.close()

    def test_read_track_leak_rejects_unsafe_filenames(self) -> None:
        """Block quotes, CRLF, and traversal names before filesystem access."""
        track = load_track(Path(__file__).resolve().parents[1] / "tracks" / "oneshot-ledgermind")
        for bad_name in ('bad"name.sql', "a\r\nb.sql", "../secret.txt", "sub/schema.sql"):
            with self.assertRaises(PolyCTFSecurityError):
                read_track_leak(track, bad_name)
        data = read_track_leak(track, "schema.sql")
        self.assertIn(b"CREATE TABLE", data)


if __name__ == "__main__":
    unittest.main()
