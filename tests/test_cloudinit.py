"""Tests for NoCloud seed rendering, pure-Python ISO9660 writer, and serial bootstrap."""

from __future__ import annotations

import base64
import tempfile
import unittest
from pathlib import Path

from polyctf.core.cloudinit import (
    build_seed_iso,
    render_seed_files,
    render_serial_bootstrap,
    write_iso9660_pure,
)


class TestCloudInit(unittest.TestCase):
    """Verify NoCloud payloads and ECMA-119 ISO9660 image generation."""

    def test_render_seed_files_contains_base64_flags_and_runcmd(self) -> None:
        """Dynamic flags and POSIX setup script are encoded cleanly into user-data."""
        flag = "POLYCTF{0123456789abcdef0123456789abcdef}"
        files = render_seed_files(
            instance_id="polyctf-pilot-01-debian64",
            hostname="pilot-01-debian64",
            flag_dir="/var/lib/polyctf",
            flag_files={"flag1.txt": flag},
            provision_script="#!/bin/sh\necho ok\n",
        )
        self.assertIn(b"instance-id: polyctf-pilot-01-debian64", files["meta-data"])
        expected_b64 = base64.b64encode((flag + "\n").encode("utf-8"))
        self.assertIn(expected_b64, files["user-data"])
        self.assertIn(b"/opt/polyctf/setup.sh", files["user-data"])

    def test_pure_python_iso9660_has_valid_pvd_and_rock_ridge_names(self) -> None:
        """Pure-Python ISO9660 writes CD001 PVD, CIDATA label, and Rock Ridge NM entries."""
        files = render_seed_files(
            instance_id="test-1",
            hostname="host-1",
            flag_dir="/var/lib/polyctf",
            flag_files={"flag1.txt": "POLYCTF{abcdef0123456789abcdef0123456789}"},
        )
        with tempfile.TemporaryDirectory() as tmp:
            iso_path = Path(tmp) / "seed.iso"
            write_iso9660_pure(files, iso_path, label="cidata")
            raw = iso_path.read_bytes()
            self.assertEqual(len(raw) % 2048, 0)
            self.assertEqual(raw[16 * 2048 : 16 * 2048 + 7], b"\x01CD001\x01")
            self.assertEqual(raw[16 * 2048 + 40 : 16 * 2048 + 46], b"CIDATA")
            self.assertEqual(raw[17 * 2048 : 17 * 2048 + 7], b"\xffCD001\x01")
            self.assertIn(b"user-data", raw)
            self.assertIn(b"meta-data", raw)

    def test_build_seed_iso_and_serial_bootstrap(self) -> None:
        """build_seed_iso creates a non-empty ISO and serial bootstrap quotes flags safely."""
        files = {"meta-data": b"instance-id: x\n", "user-data": b"#cloud-config\n"}
        with tempfile.TemporaryDirectory() as tmp:
            iso_path, backend = build_seed_iso(files, Path(tmp) / "out.iso")
            self.assertTrue(iso_path.is_file())
            self.assertGreater(iso_path.stat().st_size, 2048)
            self.assertIn(backend, ("xorriso", "genisoimage", "mkisofs", "python-iso9660"))
        snippet = render_serial_bootstrap("/var/lib/polyctf", {"flag1.txt": "POLYCTF{abc}"})
        self.assertIn("chmod 0640 /var/lib/polyctf/flag1.txt", snippet)

    def test_render_seed_files_injects_ssh_keys_and_offline_sshd_bootstrap(self) -> None:
        """NoCloud user-data disables offline apt stalls, injects keys, and starts sshd."""
        pubkey = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAITESTKEY user@host"
        files = render_seed_files(
            instance_id="polyctf-pilot-01-alpine",
            hostname="pilot-01-alpine",
            flag_dir="/var/lib/polyctf",
            flag_files={"flag1.txt": "POLYCTF{abc}"},
            ssh_authorized_keys=[pubkey],
            default_user="alpine",
        )
        ud = files["user-data"].decode("utf-8")
        self.assertIn("package_update: false", ud)
        self.assertIn("package_upgrade: false", ud)
        self.assertIn("ssh_authorized_keys:", ud)
        self.assertIn(pubkey, ud)
        self.assertIn("UseDNS no", ud)
        self.assertIn("rc-update add sshd default", ud)
        self.assertIn("s/^alpine:!/alpine:*/", ud)


if __name__ == "__main__":
    unittest.main()
