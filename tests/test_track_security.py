"""Tests for security guards, URL validation, and safe Track Pack import."""

from __future__ import annotations

import os
import random
import shutil
import tempfile
import unittest
from pathlib import Path

from polyctf.core.images import parse_checksum_line
from polyctf.core.security import (
    PolyCTFSecurityError,
    ensure_loopback_host,
    ensure_within,
    escape_qemu_opt,
    validate_git_source,
    validate_hex_digest,
    validate_https_url,
    validate_identifier,
    validate_port,
    validate_safe_filename,
    validate_unix_socket_path,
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

    def test_path_containment_and_symlink_escape(self) -> None:
        """ensure_within rejects traversal and symlinks pointing outside base_dir."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / "sandbox"
            outside = root / "outside.txt"
            base.mkdir()
            outside.write_text("secret", encoding="utf-8")
            ok = ensure_within(base, Path("nested/file.txt"))
            self.assertTrue(ok.is_relative_to(base.resolve()))
            with self.assertRaises(PolyCTFSecurityError):
                ensure_within(base, Path("../escape.txt"))
            if os.name == "posix":
                link = base / "escape_link"
                link.symlink_to(outside)
                with self.assertRaises(PolyCTFSecurityError):
                    ensure_within(base, Path("escape_link"))

    def test_https_url_allowlist_and_userinfo_rejection(self) -> None:
        """HTTPS validation blocks userinfo spoofing, control chars, and disallowed hosts."""
        allowed = frozenset({"cloud.debian.org"})
        url = "https://cloud.debian.org/a.qcow2"
        self.assertEqual(validate_https_url(url, allowed_hosts=allowed), url)
        bad_urls = (
            "http://cloud.debian.org/a.qcow2",
            "https://user:pass@cloud.debian.org/a.qcow2",
            "https://cloud.debian.org@evil.example/a.qcow2",
            "https://evil.example/a.qcow2",
            "https://cloud.debian.org/a.qcow2\r\nX: 1",
            "https://cloud.debian.org/a b.qcow2",
        )
        for bad in bad_urls:
            with self.subTest(bad=bad):
                with self.assertRaises(PolyCTFSecurityError):
                    validate_https_url(bad, allowed_hosts=allowed)

    def test_git_source_validation_and_deterministic_fuzz(self) -> None:
        """Forbidden protocols, command separators, and option injection are rejected."""
        fixed_bad = (
            "--upload-pack=sh",
            "file:///etc/passwd",
            "ext::sh -c id",
            "git://host/repo",
            "http://x/y",
            "git@github.com:org/repo;id",
            "git@github.com:org/repo --upload-pack=id",
            "git@github.com:../escape",
            "git@github.com:org/repo\nmalicious",
            "https://user:pass@github.com/org/repo.git",
        )
        for bad_git in fixed_bad:
            with self.subTest(bad_git=bad_git):
                with self.assertRaises(PolyCTFSecurityError):
                    validate_git_source(bad_git)
        rng = random.Random(20261221)
        tokens = (";", "\n", "\r", "\x00", " ", "`", "$(id)", "--upload-pack=x", "..")
        for _ in range(30):
            tok = rng.choice(tokens)
            with self.assertRaises(PolyCTFSecurityError):
                validate_git_source(f"git@example.com:org/repo{tok}end")
        self.assertEqual(validate_git_source("https://github.com/GabrielFrigo4/polyctf.git")[0], "git")
        self.assertEqual(validate_git_source("git@github.com:GabrielFrigo4/polyctf.git")[0], "git")

    def test_new_security_helpers(self) -> None:
        """validate_hex_digest, validate_safe_filename, escape_qemu_opt, and socket path guard work."""
        self.assertEqual(validate_hex_digest("A" * 64, "sha256"), "a" * 64)
        self.assertEqual(validate_hex_digest("b" * 128, "sha512"), "b" * 128)
        with self.assertRaises(PolyCTFSecurityError):
            validate_hex_digest("z" * 64, "sha256")
        with self.assertRaises(PolyCTFSecurityError):
            validate_hex_digest("a" * 32, "md5")
        self.assertEqual(validate_safe_filename("debian-13.qcow2"), "debian-13.qcow2")
        for bad_name in ("../a", "a/b", "a\\b", ".hidden", "CON.txt"):
            with self.assertRaises(PolyCTFSecurityError):
                validate_safe_filename(bad_name)
        self.assertEqual(escape_qemu_opt("/safe/path.qcow2"), "/safe/path.qcow2")
        with self.assertRaises(PolyCTFSecurityError):
            escape_qemu_opt("/bad,readonly=off")
        self.assertEqual(validate_unix_socket_path(Path("/tmp/a.sock")), Path("/tmp/a.sock"))
        with self.assertRaises(PolyCTFSecurityError):
            validate_unix_socket_path(Path("/" + "a" * 105 + ".sock"))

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

    def test_import_track_pack_git_clone_is_bounded_by_timeout(self) -> None:
        """Git subprocesses in import_track_pack receive the timeout argument."""
        from unittest import mock

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch("polyctf.core.tracks.subprocess.run", side_effect=OSError("stop")) as run:
                with self.assertRaises(Exception):
                    import_track_pack("https://github.com/example/track-pack.git", Path(tmp), timeout=7)
            self.assertTrue(run.called)
            self.assertEqual(run.call_args.kwargs.get("timeout"), 7)


if __name__ == "__main__":
    unittest.main()
