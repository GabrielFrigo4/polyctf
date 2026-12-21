"""Tests for security guards, URL validation, and safe Track Pack import."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from polyctf.core.images import parse_checksum_line
from polyctf.core.security import (
    PolyCTFSecurityError,
    ensure_loopback_host,
    ensure_within,
    validate_git_source,
    validate_https_url,
    validate_identifier,
    validate_port,
)
from polyctf.core.tracks import builtin_tracks_dir, import_track_pack


class TestSecurityAndTracks(unittest.TestCase):
    """Verify input validation, traversal prevention, and safe track import."""

    def test_identifier_validation_boundaries(self) -> None:
        """Valid identifiers pass; traversal, delimiters, and Windows reserved names fail."""
        self.assertEqual(validate_identifier("pilot-01"), "pilot-01")
        for bad in ("", "../etc", "a:b", "CON", "con", "nul", "com1", "-dash", "UPPER", "a" * 65):
            with self.assertRaises(PolyCTFSecurityError):
                validate_identifier(bad)

    def test_loopback_and_port_guards(self) -> None:
        """Only loopback hosts and valid integer TCP ports are accepted."""
        self.assertEqual(ensure_loopback_host("127.0.0.1"), "127.0.0.1")
        self.assertEqual(ensure_loopback_host("localhost"), "127.0.0.1")
        for bad_host in ("0.0.0.0", "::", "", "192.168.1.10"):
            with self.assertRaises(PolyCTFSecurityError):
                ensure_loopback_host(bad_host)
        self.assertEqual(validate_port(8787), 8787)
        for bad_port in (0, -1, 65536, True, "8787"):
            with self.assertRaises(PolyCTFSecurityError):
                validate_port(bad_port)

    def test_path_containment_blocks_escape(self) -> None:
        """ensure_within rejects paths escaping the base directory."""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "sandbox"
            base.mkdir()
            ok = ensure_within(base, Path("nested/file.txt"))
            self.assertTrue(ok.is_relative_to(base.resolve()))
            with self.assertRaises(PolyCTFSecurityError):
                ensure_within(base, Path("../escape.txt"))

    def test_git_and_https_url_validation(self) -> None:
        """Forbidden protocols and option injection are rejected."""
        self.assertEqual(validate_https_url("https://cloud.debian.org/a.qcow2"), "https://cloud.debian.org/a.qcow2")
        with self.assertRaises(PolyCTFSecurityError):
            validate_https_url("http://cloud.debian.org/a.qcow2")
        for bad_git in ("--upload-pack=sh", "file:///etc/passwd", "ext::sh -c id", "git://host/repo", "http://x/y"):
            with self.assertRaises(PolyCTFSecurityError):
                validate_git_source(bad_git)
        self.assertEqual(validate_git_source("https://github.com/GabrielFrigo4/polyctf.git")[0], "git")

    def test_local_track_pack_import(self) -> None:
        """Importing a local Track Pack validates track.toml and copies into destination."""
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src_track"
            dst = Path(tmp) / "dest_tracks"
            shutil.copytree(builtin_tracks_dir() / "pilot-01", src)
            spec = import_track_pack(str(src), dst)
            self.assertEqual(spec.track_id, "pilot-01")
            self.assertTrue((dst / "pilot-01" / "track.toml").is_file())

    def test_parse_gnu_and_bsd_checksum_manifests(self) -> None:
        """Checksum parser handles both Debian SHA512SUMS and FreeBSD CHECKSUM.SHA512."""
        digest = "a" * 128
        gnu_line = f"{digest}  debian-13-genericcloud-amd64.qcow2\n"
        bsd_line = f"SHA512 (FreeBSD-15.2-RELEASE-amd64-BASIC-CLOUDINIT-ufs.qcow2.xz) = {digest}\n"
        self.assertEqual(parse_checksum_line(gnu_line, "debian-13-genericcloud-amd64.qcow2", "sha512"), digest)
        self.assertEqual(
            parse_checksum_line(bsd_line, "FreeBSD-15.2-RELEASE-amd64-BASIC-CLOUDINIT-ufs.qcow2.xz", "sha512"),
            digest,
        )


if __name__ == "__main__":
    unittest.main()
