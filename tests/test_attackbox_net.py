"""Tests for AttackBox planning and isolated QEMU arena networking."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from polyctf.core.attackbox import build_attackbox_plan, format_attackbox_commands
from polyctf.core.cloudinit import render_seed_files, render_serial_bootstrap
from polyctf.core.hypervisor import VmLaunchSpec, build_qemu_cmd
from polyctf.core.security import PolyCTFSecurityError


class TestAttackBoxNet(unittest.TestCase):
    """Verify isolated net1 arena wiring, path limits, and secret non-leakage."""

    def test_attackbox_plan_vm_and_container_opt_in(self) -> None:
        """VM AttackBox works unprivileged; container AttackBox requires explicit opt-in."""
        vm_plan = build_attackbox_plan("debian", mode="vm", host_os="linux")
        self.assertEqual(vm_plan["runtime"], "qemu")
        self.assertNotIn("secret.key", vm_plan["userdata"])
        self.assertNotIn("state.db", vm_plan["userdata"])

        with self.assertRaises(PolyCTFSecurityError):
            build_attackbox_plan("debian", mode="container", host_os="linux", allow_system_containers=False)

        c_plan = build_attackbox_plan("debian", mode="container", host_os="linux", allow_system_containers=True)
        self.assertEqual(c_plan["runtime"], "incus")

        ssh_cmd, con_cmd = format_attackbox_commands(22222, "debian", "vm", "qemu", "ab-debian")
        self.assertIn("127.0.0.1", ssh_cmd)
        self.assertIn("ab-debian", con_cmd)

    def test_arena_unix_and_loopback_tcp_netdev_reject_mcast(self) -> None:
        """Arena net1 uses unix stream or 127.0.0.1 socket, never multicast."""
        with tempfile.TemporaryDirectory() as tmp:
            runtime = Path(tmp)
            unix_spec = VmLaunchSpec(
                track_id="pilot-01",
                os_id="debian",
                overlay_path=runtime / "o.qcow2",
                seed_path=runtime / "s.iso",
                runtime_dir=runtime,
                arena_socket=runtime / "arena.sock",
                arena_role="server",
                arena_mode="unix",
            )
            with patch("sys.platform", "linux"), patch("polyctf.core.hypervisor._is_windows", return_value=False):
                unix_joined = " ".join(build_qemu_cmd(unix_spec))
            self.assertIn("id=net1", unix_joined)
            self.assertIn("addr.type=unix", unix_joined)
            self.assertNotIn("mcast=", unix_joined)

            tcp_spec = VmLaunchSpec(
                track_id="pilot-01",
                os_id="openbsd",
                overlay_path=runtime / "o.qcow2",
                seed_path=runtime / "s.iso",
                runtime_dir=runtime,
                arena_port=45555,
                arena_role="client",
                arena_mode="tcp",
            )
            with patch("sys.platform", "linux"), patch("polyctf.core.hypervisor._is_windows", return_value=False):
                tcp_joined = " ".join(build_qemu_cmd(tcp_spec))
            self.assertIn("127.0.0.1:45555", tcp_joined)
            self.assertNotIn("mcast=", tcp_joined)

    def test_rejects_long_sun_path_and_comma_injection(self) -> None:
        """Socket paths >= 100 bytes and commas in QEMU paths raise PolyCTFSecurityError."""
        with tempfile.TemporaryDirectory() as tmp:
            runtime = Path(tmp)
            long_sock = Path("/" + "a" * 102 + ".sock")
            with patch("polyctf.core.hypervisor._is_windows", return_value=False), self.assertRaises(PolyCTFSecurityError):
                build_qemu_cmd(
                    VmLaunchSpec(
                        track_id="pilot-01",
                        os_id="debian",
                        overlay_path=runtime / "o.qcow2",
                        seed_path=runtime / "s.iso",
                        runtime_dir=runtime,
                        arena_socket=long_sock,
                        arena_role="server",
                        arena_mode="unix",
                    )
                )
            with self.assertRaises(PolyCTFSecurityError):
                build_qemu_cmd(
                    VmLaunchSpec(
                        track_id="pilot-01",
                        os_id="debian",
                        overlay_path=runtime / "bad,readonly=off.qcow2",
                        seed_path=runtime / "s.iso",
                        runtime_dir=runtime,
                    )
                )

    def test_cloudinit_and_serial_bootstrap_support_arena_ip(self) -> None:
        """Seed network-config and OpenBSD/NetBSD serial bootstrap configure arena IP."""
        files = render_seed_files(
            instance_id="ab-1",
            hostname="ab-1",
            flag_dir="/var/lib/polyctf",
            flag_files={"flag1.txt": "POLYCTF{abc}"},
            arena_ip="10.77.0.10/24",
        )
        net_cfg = files["network-config"].decode("utf-8")
        self.assertIn("10.77.0.10/24", net_cfg)
        self.assertNotIn("gateway4:", net_cfg)
        obsd = render_serial_bootstrap("/var/lib/polyctf", {"flag1.txt": "POLYCTF{abc}"}, os_id="openbsd", arena_ip="10.77.0.11/24")
        nbsd = render_serial_bootstrap("/var/lib/polyctf", {"flag1.txt": "POLYCTF{abc}"}, os_id="netbsd", arena_ip="10.77.0.12/24")
        self.assertIn("/etc/hostname.vio1", obsd)
        self.assertIn("/etc/ifconfig.vioif1", nbsd)


if __name__ == "__main__":
    unittest.main()
