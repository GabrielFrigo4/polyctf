"""Tests for opt-in system container backends (Incus, FreeBSD jail, OmniOS zone)."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from polyctf.core.containers import (
    ContainerLaunchSpec,
    build_container_cmd,
    stop_container_cmd,
)
from polyctf.core.security import PolyCTFSecurityError


class TestContainerBackends(unittest.TestCase):
    """Verify opt-in gates, zero privilege escalation, and bind-mount guards."""

    def test_requires_explicit_opt_in(self) -> None:
        """All system container runtimes fail closed without allow_system_containers=True."""
        cases = (
            ("linux", "incus", "debian"),
            ("freebsd", "jail", "freebsd"),
            ("illumos", "zone", "omnios"),
        )
        for host_os, runtime, os_id in cases:
            with self.subTest(host_os=host_os, runtime=runtime):
                spec = ContainerLaunchSpec(
                    name="polyctf-c1",
                    track_id="pilot-01",
                    os_id=os_id,
                    runtime=runtime,
                    host_os=host_os,
                )
                with self.assertRaises(PolyCTFSecurityError):
                    build_container_cmd(spec)

    def test_commands_never_escalate_privileges_and_are_hardened(self) -> None:
        """Generated container commands omit sudo/doas/pfexec and enforce isolation."""
        forbidden_bins = {"sudo", "doas", "pfexec", "su"}

        incus_cmd = build_container_cmd(
            ContainerLaunchSpec(
                name="polyctf-incus",
                track_id="pilot-01",
                os_id="alpine",
                runtime="incus",
                host_os="linux",
            ),
            allow_system_containers=True,
        )
        self.assertNotIn(incus_cmd[0], forbidden_bins)
        self.assertIn("security.privileged=false", incus_cmd)
        self.assertIn("security.nesting=false", incus_cmd)

        with patch("polyctf.core.containers.shutil.which", return_value=None):
            jail_cmd = build_container_cmd(
                ContainerLaunchSpec(
                    name="polyctf-jail",
                    track_id="pilot-01",
                    os_id="freebsd",
                    runtime="jail",
                    host_os="freebsd",
                ),
                allow_system_containers=True,
            )
        self.assertNotIn(jail_cmd[0], forbidden_bins)
        self.assertIn("vnet", jail_cmd)
        self.assertIn("enforce_statfs=2", jail_cmd)

        zone_cmd = build_container_cmd(
            ContainerLaunchSpec(
                name="polyctf-zone",
                track_id="pilot-01",
                os_id="omnios",
                runtime="zone",
                host_os="illumos",
            ),
            allow_system_containers=True,
        )
        self.assertNotIn(zone_cmd[0], forbidden_bins)
        self.assertIn("ip-type=exclusive", " ".join(zone_cmd))

        self.assertEqual(stop_container_cmd("incus", "polyctf-incus"), ["incus", "stop", "polyctf-incus"])
        with patch("polyctf.core.containers.shutil.which", return_value=None):
            self.assertEqual(stop_container_cmd("jail", "polyctf-jail"), ["jail", "-r", "polyctf-jail"])
        self.assertEqual(stop_container_cmd("zone", "polyctf-zone"), ["zoneadm", "-z", "polyctf-zone", "halt"])

    def test_dangerous_bind_mounts_are_blocked(self) -> None:
        """Root, /etc, and daemon socket bind mounts are rejected."""
        for bad_mount in (
            "/:/mnt/host",
            "/etc:/mnt/etc",
            "/etc/shadow:/mnt/shadow",
            "/var/lib/incus/unix.socket:/incus.sock",
            "/var/run/docker.sock:/var/run/docker.sock",
        ):
            with self.subTest(bad_mount=bad_mount):
                spec = ContainerLaunchSpec(
                    name="polyctf-bad",
                    track_id="pilot-01",
                    os_id="debian",
                    runtime="incus",
                    host_os="linux",
                    bind_mounts=(bad_mount,),
                )
                with self.assertRaises(PolyCTFSecurityError):
                    build_container_cmd(spec, allow_system_containers=True)


if __name__ == "__main__":
    unittest.main()
