"""Tests for QEMU command construction, loopback isolation, and CoW overlay command."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from polyctf.core.hypervisor import (
    VmLaunchSpec,
    allocate_loopback_ports,
    build_qemu_cmd,
    deterministic_mac,
    doctor,
)
from polyctf.core.images import build_cow_overlay_cmd
from polyctf.core.security import PolyCTFSecurityError


class TestQemuAndHypervisor(unittest.TestCase):
    """Verify QEMU isolation invariants, port forwarding, and CoW commands."""

    def test_qemu_cmd_enforces_restrict_and_loopback_hostfwd(self) -> None:
        """QEMU networking uses user-mode with restrict=on and 127.0.0.1 hostfwd."""
        with tempfile.TemporaryDirectory() as tmp:
            runtime = Path(tmp)
            spec = VmLaunchSpec(
                track_id="pilot-01",
                os_id="openbsd",
                overlay_path=runtime / "overlay.qcow2",
                seed_path=runtime / "seed.iso",
                runtime_dir=runtime,
                port_forwards={22: 22221, 8081: 28081},
                accel="tcg",
            )
            with patch("sys.platform", "linux"), patch("polyctf.core.hypervisor._is_windows", return_value=False):
                cmd = build_qemu_cmd(spec)
            joined = " ".join(cmd)
            self.assertIn("-nographic", cmd)
            self.assertIn("restrict=on", joined)
            self.assertIn("hostfwd=tcp:127.0.0.1:22221-:22", joined)
            self.assertIn("hostfwd=tcp:127.0.0.1:28081-:8081", joined)
            self.assertNotIn("hostfwd=tcp::", joined)

    def test_qemu_cmd_rejects_non_loopback_bind(self) -> None:
        """Binding QEMU hostfwd to 0.0.0.0 is blocked."""
        with tempfile.TemporaryDirectory() as tmp:
            runtime = Path(tmp)
            spec = VmLaunchSpec(
                track_id="pilot-01",
                os_id="debian",
                overlay_path=runtime / "o.qcow2",
                seed_path=runtime / "s.iso",
                runtime_dir=runtime,
                port_forwards={22: 22222},
            )
            with self.assertRaises(PolyCTFSecurityError):
                build_qemu_cmd(spec, bind_host="0.0.0.0")

    def test_cow_overlay_cmd_explicit_backing_format(self) -> None:
        """qemu-img CoW command explicitly passes -F qcow2 to prevent format probing."""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "base.qcow2"
            delta = Path(tmp) / "delta.qcow2"
            cmd = build_cow_overlay_cmd(base, delta)
            self.assertEqual(cmd[:6], ["qemu-img", "create", "-f", "qcow2", "-F", "qcow2"])

    def test_allocate_loopback_ports_and_mac_determinism(self) -> None:
        """Allocated ports are distinct valid TCP ports and MAC is deterministic."""
        ports = allocate_loopback_ports([22, 8081, 8083])
        self.assertEqual(set(ports.keys()), {22, 8081, 8083})
        self.assertEqual(len(set(ports.values())), 3)
        mac1 = deterministic_mac("pilot-01", "freebsd")
        mac2 = deterministic_mac("pilot-01", "freebsd")
        self.assertEqual(mac1, mac2)
        self.assertTrue(mac1.startswith("52:54:00:"))

    def test_doctor_returns_structured_payload(self) -> None:
        """doctor() reports required host keys without raising."""
        info = doctor()
        for key in ("python", "platform", "accel", "iso_builder", "ready"):
            self.assertIn(key, info)


if __name__ == "__main__":
    unittest.main()
