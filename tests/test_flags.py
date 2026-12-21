"""Tests for dynamic HMAC-SHA256 flag derivation and verification."""

from __future__ import annotations

import hmac
import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from polyctf.core.flags import derive_flag, generate_track_flags, load_or_create_secret, verify_flag
from polyctf.core.security import PolyCTFSecurityError


class TestDynamicFlags(unittest.TestCase):
    """Verify cryptographic invariants of PolyCTF dynamic flags."""

    def test_secret_creation_persistence_and_permissions(self) -> None:
        """Secret key is created once with 32 bytes and mode 0600."""
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp)
            first = load_or_create_secret(data_dir)
            second = load_or_create_secret(data_dir)
            self.assertEqual(len(first), 32)
            self.assertEqual(first, second)
            if os.name == "posix":
                mode = stat.S_IMODE((data_dir / "secret.key").stat().st_mode)
                self.assertEqual(mode, 0o600)

    def test_corrupted_secret_raises_security_error(self) -> None:
        """Existing truncated secret.key fails closed instead of silently rotating."""
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = Path(tmp)
            secret_path = data_dir / "secret.key"
            secret_path.write_bytes(b"short")
            with self.assertRaises(PolyCTFSecurityError):
                load_or_create_secret(data_dir)
            self.assertEqual(secret_path.read_bytes(), b"short")

    def test_flag_format_determinism_and_domain_separation(self) -> None:
        """Flags follow POLYCTF{hex32} and never collide across track, OS, or level."""
        secret = b"0" * 32
        f1 = derive_flag("pilot-01", "debian", 1, secret)
        f1_again = derive_flag("pilot-01", "debian", 1, secret)
        f_os = derive_flag("pilot-01", "openbsd", 1, secret)
        f_lvl = derive_flag("pilot-01", "debian", 2, secret)
        f_trk = derive_flag("pilot-02", "debian", 1, secret)

        self.assertEqual(f1, f1_again)
        self.assertRegex(f1, r"^POLYCTF\{[0-9a-f]{32}\}$")
        self.assertEqual(len({f1, f_os, f_lvl, f_trk}), 4)

    def test_verify_flag_uses_compare_digest_and_handles_edge_inputs(self) -> None:
        """Constant-time verification invokes hmac.compare_digest and handles bad inputs."""
        secret = b"k" * 32
        expected = derive_flag("pilot-01", "freebsd", 3, secret)
        with mock.patch("hmac.compare_digest", wraps=hmac.compare_digest) as spy:
            self.assertTrue(verify_flag(f"  {expected}\n", "pilot-01", "freebsd", 3, secret))
            self.assertGreaterEqual(spy.call_count, 1)
        flipped = "1" if expected[-2] == "0" else "0"
        self.assertFalse(verify_flag(expected[:-2] + flipped + "}", "pilot-01", "freebsd", 3, secret))
        self.assertFalse(verify_flag(expected, "pilot-01", "debian", 3, secret))
        self.assertFalse(verify_flag("POLYCTF{não-ascii}", "pilot-01", "freebsd", 3, secret))
        self.assertFalse(verify_flag("A" * 1024, "pilot-01", "freebsd", 3, secret))
        self.assertFalse(verify_flag(12345, "pilot-01", "freebsd", 3, secret))

    def test_rejects_delimiter_and_boolean_level(self) -> None:
        """Colon delimiters and boolean level values are strictly rejected."""
        secret = b"s" * 32
        with self.assertRaises(PolyCTFSecurityError):
            derive_flag("pilot:01", "debian", 1, secret)
        with self.assertRaises(PolyCTFSecurityError):
            derive_flag("pilot-01", "debian", True, secret)

    def test_generate_track_flags_matrix(self) -> None:
        """Generating flags for multiple levels returns unique values per level."""
        flags = generate_track_flags("pilot-01", "openbsd", [1, 2, 3], b"x" * 32)
        self.assertEqual(set(flags.keys()), {1, 2, 3})
        self.assertEqual(len(set(flags.values())), 3)


if __name__ == "__main__":
    unittest.main()
