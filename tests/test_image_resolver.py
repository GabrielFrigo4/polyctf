"""Offline tests for dynamic latest-version image resolution and download guards."""

from __future__ import annotations

import lzma
import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

from polyctf.core.images import (
    _HttpsOnlyRedirectHandler,
    decompress_xz,
    parse_checksum_line,
    resolve_latest_image,
)
from polyctf.core.security import PolyCTFSecurityError


class TestImageResolver(unittest.TestCase):
    """Verify deterministic natural-version resolution for all 7 VM OSes."""

    def test_resolve_all_seven_vm_oses_with_fixtures(self) -> None:
        """Resolver picks numerically highest versions including 10 > 9 and 15.10 > 15.2."""
        fixtures = {
            "debian": "Codename: trixie\nVersion: 13\n",
            "rocky": '<a href="9/">9/</a><a href="10/">10/</a>',
            "alpine": (
                '<a href="nocloud_alpine-3.9.0-x86_64-bios-cloudinit-metal-r0.qcow2">x</a>'
                '<a href="nocloud_alpine-3.21.2-x86_64-bios-cloudinit-metal-r0.qcow2">x</a>'
            ),
            "freebsd": '<a href="15.2-RELEASE/">15.2</a><a href="15.10-RELEASE/">15.10</a>',
            "openbsd": '<a href="7.9/">7.9</a><a href="8.0/">8.0</a>',
            "netbsd": '<a href="9.4/">9.4</a><a href="10.1/">10.1</a>',
            "omnios": '<a href="omnios-r151052.cloud.qcow2">a</a><a href="omnios-r151054.cloud.qcow2">b</a>',
        }
        expected_versions = {
            "debian": "13-trixie",
            "rocky": "10",
            "alpine": "3.21.2",
            "freebsd": "15.10-RELEASE",
            "openbsd": "8.0",
            "netbsd": "10.1",
            "omnios": "r151054",
        }
        for os_id, body in fixtures.items():
            with self.subTest(os_id=os_id):
                spec = resolve_latest_image(os_id, fetcher=lambda _u, b=body: b)
                self.assertEqual(spec.resolved_version, expected_versions[os_id])

        rocky_v2 = resolve_latest_image("rocky", fetcher=lambda _u: fixtures["rocky"], cpu_v3=False)
        self.assertEqual(rocky_v2.resolved_version, "9")

    def test_parse_omnios_single_token_and_openbsd_signify(self) -> None:
        """Checksum parser supports OmniOS single-token sha256 and OpenBSD SHA256.sig."""
        sha256_hex = "b" * 64
        self.assertEqual(
            parse_checksum_line(sha256_hex + "\n", "omnios-r151054.cloud.qcow2", "sha256"),
            sha256_hex,
        )
        sig_manifest = (
            "untrusted comment: verify with openbsd-80-base.pub\n"
            "RWRxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx\n"
            f"SHA256 (install80.img) = {sha256_hex}\n"
        )
        self.assertEqual(parse_checksum_line(sig_manifest, "install80.img", "sha256"), sha256_hex)

    def test_redirect_handler_blocks_downgrade_and_foreign_host(self) -> None:
        """_HttpsOnlyRedirectHandler rejects http:// downgrade and off-allowlist hosts."""
        handler = _HttpsOnlyRedirectHandler(frozenset({"cloud.debian.org"}))
        req = urllib.request.Request("https://cloud.debian.org/debian.qcow2")
        with self.assertRaises(PolyCTFSecurityError):
            handler.redirect_request(req, None, 302, "Found", {}, "http://cloud.debian.org/debian.qcow2")
        with self.assertRaises(PolyCTFSecurityError):
            handler.redirect_request(req, None, 302, "Found", {}, "https://evil.example/debian.qcow2")

    def test_decompress_xz_enforces_max_bytes(self) -> None:
        """decompress_xz aborts and removes .part when output exceeds max_bytes."""
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "bomb.xz"
            dest = Path(tmp) / "out.img"
            src.write_bytes(lzma.compress(b"A" * 2048))
            with self.assertRaises(PolyCTFSecurityError):
                decompress_xz(src, dest, max_bytes=1024)
            self.assertFalse(dest.exists())
            self.assertFalse(dest.with_suffix(dest.suffix + ".part").exists())


if __name__ == "__main__":
    unittest.main()
