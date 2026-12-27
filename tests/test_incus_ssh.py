"""Unit tests for Incus sshd and authorized_keys provisioning."""

from __future__ import annotations

import subprocess
import unittest
from unittest import mock

from polyctf.core import containers


class TestIncusSshProvisioning(unittest.TestCase):
    def test_extract_incus_proxy_ssh_matches_only_port_22_proxy(self) -> None:
        cmd_ssh = [
            "incus",
            "config",
            "device",
            "add",
            "polyctf-badgeforge-alpine",
            "port-22",
            "proxy",
            "listen=tcp:127.0.0.1:40753",
            "connect=tcp:127.0.0.1:22",
        ]
        cmd_http = [
            "incus",
            "config",
            "device",
            "add",
            "polyctf-badgeforge-alpine",
            "port-8092",
            "proxy",
            "listen=tcp:127.0.0.1:47301",
            "connect=tcp:127.0.0.1:8092",
        ]
        self.assertEqual(containers._extract_incus_proxy_ssh(cmd_ssh), ("polyctf-badgeforge-alpine", 40753))
        self.assertIsNone(containers._extract_incus_proxy_ssh(cmd_http))
        self.assertIsNone(containers._extract_incus_proxy_ssh(["incus", "launch", "images:alpine"]))

    def test_provision_script_covers_alpine_and_attackbox_user(self) -> None:
        pubkey = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAITestKey user@host"
        script = containers._render_incus_ssh_provision_script(pubkey, ssh_user="alpine")
        self.assertIn("apk add --no-cache openssh", script)
        self.assertIn("apt-get install -y openssh-server", script)
        self.assertIn("dnf install -y openssh-server", script)
        self.assertIn("ssh-keygen -A", script)
        self.assertIn("PermitRootLogin yes", script)
        self.assertIn("PubkeyAuthentication yes", script)
        self.assertIn("chmod 0600", script)
        self.assertIn("install_key root /root", script)
        self.assertIn("EXTRA_USER=alpine", script)
        self.assertIn("sed -i \"s/^${_u}:!/${_u}:*/\" /etc/shadow", script)

    def test_provision_incus_ssh_infers_attackbox_user_and_waits_for_banner(self) -> None:
        calls: list[tuple[list[str], str]] = []

        def fake_run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
            calls.append((cmd, str(kwargs.get("input", ""))))
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

        waited: list[tuple[str, int]] = []

        def fake_wait(host: str, port: int) -> str:
            waited.append((host, port))
            return "SSH-2.0-OpenSSH_10.0"

        banner = containers.provision_incus_ssh(
            "polyctf-attackbox-alpine",
            38031,
            pubkey="ssh-ed25519 AAAATest unit@test",
            run_fn=fake_run,
            wait_fn=fake_wait,
        )
        self.assertEqual(banner, "SSH-2.0-OpenSSH_10.0")
        self.assertEqual(waited, [("127.0.0.1", 38031)])
        self.assertEqual(calls[0][0], ["incus", "exec", "polyctf-attackbox-alpine", "--", "/bin/sh", "-s"])
        self.assertIn("EXTRA_USER=alpine", calls[0][1])

    def test_run_container_cmd_triggers_ssh_provision_after_port_22_proxy(self) -> None:
        cmd = [
            "incus",
            "config",
            "device",
            "add",
            "polyctf-badgeforge-alpine",
            "port-22",
            "proxy",
            "listen=tcp:127.0.0.1:41234",
            "connect=tcp:127.0.0.1:22",
        ]
        ok = subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
        with mock.patch("polyctf.core.containers.subprocess.run", return_value=ok), mock.patch(
            "polyctf.core.containers.provision_incus_ssh"
        ) as mock_prov:
            containers.run_container_cmd(cmd)
        mock_prov.assert_called_once_with("polyctf-badgeforge-alpine", 41234)


if __name__ == "__main__":
    unittest.main()
