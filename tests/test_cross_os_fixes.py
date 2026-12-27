"""Unit tests covering Incus proxy/delete, Windows OVMF detection, and QEMU AttackBox bootstrap."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from polyctf.core import containers, hypervisor
from polyctf.core.engine import PolyCTFEngine


class TestIncusLifecycleAndProxy(unittest.TestCase):
    def test_build_incus_proxy_cmds_uses_loopback(self) -> None:
        cmds = containers.build_incus_proxy_cmds("polyctf-badgeforge-alpine", {22: 22222, 8080: 38080})
        self.assertEqual(
            cmds,
            [
                [
                    "incus",
                    "config",
                    "device",
                    "add",
                    "polyctf-badgeforge-alpine",
                    "port-22",
                    "proxy",
                    "listen=tcp:127.0.0.1:22222",
                    "connect=tcp:127.0.0.1:22",
                ],
                [
                    "incus",
                    "config",
                    "device",
                    "add",
                    "polyctf-badgeforge-alpine",
                    "port-8080",
                    "proxy",
                    "listen=tcp:127.0.0.1:38080",
                    "connect=tcp:127.0.0.1:8080",
                ],
            ],
        )

    def test_delete_container_cmd_removes_incus_orphan(self) -> None:
        self.assertEqual(
            containers.delete_container_cmd("incus", "polyctf-badgeforge-alpine"),
            ["incus", "delete", "--force", "polyctf-badgeforge-alpine"],
        )
        self.assertEqual(containers.delete_container_cmd("podman", "polyctf-p"), [])

    def test_down_vm_incus_stops_and_deletes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"POLYCTF_STATE_DIR": tmp}):
                eng = PolyCTFEngine()
                eng.store.upsert_instance(
                    {
                        "track_id": "badgeforge",
                        "os_id": "alpine",
                        "role": "target",
                        "runtime": "incus",
                        "host_os": "linux",
                        "pid": None,
                        "status": "running",
                        "overlay_path": "",
                        "seed_path": "",
                        "ports": {"22": 22222},
                        "serial_sock": "",
                        "monitor_sock": "",
                        "ssh_command": "ssh -p 22222 root@127.0.0.1",
                        "console_command": "",
                    }
                )
                calls: list[list[str]] = []

                def fake_run(cmd, **kwargs):
                    calls.append(list(cmd))
                    return mock.Mock(returncode=0, stdout="", stderr="")

                with (
                    mock.patch("polyctf.core.engine.detect_container_host", return_value="linux"),
                    mock.patch("polyctf.core.engine.shutil.which", return_value="/usr/bin/incus"),
                    mock.patch("polyctf.core.engine.subprocess.run", side_effect=fake_run),
                ):
                    res = eng.down_vm("badgeforge", "alpine", runtime="incus")
                self.assertTrue(res["stopped"])
                self.assertEqual(
                    calls,
                    [
                        ["incus", "stop", "polyctf-badgeforge-alpine"],
                        ["incus", "delete", "--force", "polyctf-badgeforge-alpine"],
                    ],
                )

    def test_dry_run_up_does_not_pollute_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"POLYCTF_STATE_DIR": tmp}):
                eng = PolyCTFEngine()
                res = eng.up_vm("sandbox-express", "alpine", dry_run=True)
                self.assertEqual(res["status"], "dry-run")
                self.assertEqual(eng.store.list_instances(), [])

    def test_down_vm_jail_finds_promoted_bastille_instance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"POLYCTF_STATE_DIR": tmp}):
                eng = PolyCTFEngine()
                eng.store.upsert_instance(
                    {
                        "track_id": "badgeforge",
                        "os_id": "freebsd",
                        "role": "target",
                        "runtime": "bastille",
                        "host_os": "freebsd",
                        "pid": None,
                        "status": "running",
                        "overlay_path": "",
                        "seed_path": "",
                        "ports": {"22": 22222},
                        "serial_sock": "polyctf_badgeforge_freebsd",
                        "monitor_sock": "192.168.10.51",
                        "ssh_command": "ssh root@192.168.10.51",
                        "console_command": "jexec polyctf_badgeforge_freebsd /bin/sh",
                    }
                )
                with (
                    mock.patch("polyctf.core.engine.detect_container_host", return_value="freebsd"),
                    mock.patch("polyctf.core.engine.destroy_freebsd_container", return_value=True) as mock_destroy,
                ):
                    res = eng.down_vm("badgeforge", "freebsd", runtime="jail")
                self.assertTrue(res["stopped"])
                mock_destroy.assert_called_once()


class TestWindowsOvmfAndQemuAttackBox(unittest.TestCase):
    def test_windows_ovmf_candidates_detect_program_files_and_scoop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pf_dir = Path(tmp) / "ProgramFiles"
            fd_path = pf_dir / "qemu" / "share" / "edk2-x86_64-code.fd"
            fd_path.parent.mkdir(parents=True, exist_ok=True)
            fd_path.write_bytes(b"uefi")
            with mock.patch.dict(os.environ, {"ProgramFiles": str(pf_dir), "USERPROFILE": str(Path(tmp) / "none")}):
                cands = hypervisor._windows_ovmf_candidates()
                self.assertIn(fd_path, cands)
                with mock.patch.object(hypervisor, "OVMF_CANDIDATES", ()):
                    self.assertEqual(hypervisor.locate_ovmf(), fd_path)

    def test_attackbox_vm_qemu_creates_overlay_and_seed_before_launch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"POLYCTF_STATE_DIR": tmp}):
                eng = PolyCTFEngine()
                events: list[str] = []

                def fake_ensure(_dir, _os):
                    events.append("ensure_base_image")
                    p = Path(tmp) / "alpine-base.qcow2"
                    p.write_bytes(b"qcow2")
                    return p

                def fake_overlay(_base, ov):
                    events.append("create_cow_overlay")
                    ov.write_bytes(b"overlay")
                    return ov

                def fake_seed(_files, dest):
                    events.append("build_seed_iso")
                    dest.write_bytes(b"iso")
                    return (dest, "pure-python")

                fake_proc = mock.Mock(pid=4242)
                fake_proc.poll.return_value = None

                with (
                    mock.patch("polyctf.core.hypervisor.sys.platform", "win32"),
                    mock.patch("polyctf.core.engine.detect_container_host", return_value="windows"),
                    mock.patch("polyctf.core.engine.detect_host_accel", return_value=("whpx", "max")),
                    mock.patch("polyctf.core.engine.shutil.which", return_value="C:/qemu/qemu-system-x86_64.exe"),
                    mock.patch("polyctf.core.engine.ensure_base_image", side_effect=fake_ensure),
                    mock.patch("polyctf.core.engine.create_cow_overlay", side_effect=fake_overlay),
                    mock.patch("polyctf.core.engine.build_seed_iso", side_effect=fake_seed),
                    mock.patch("polyctf.core.engine.subprocess.Popen", return_value=fake_proc),
                    mock.patch("polyctf.core.engine.time.sleep", return_value=None),
                ):
                    res = eng.attackbox_up("alpine", mode="vm", dry_run=False)
                self.assertEqual(res["status"], "running")
                self.assertEqual(res["pid"], 4242)
                self.assertEqual(events, ["ensure_base_image", "create_cow_overlay", "build_seed_iso"])
                self.assertTrue(res["overlay_path"].endswith("overlay.qcow2"))
                self.assertTrue(res["seed_path"].endswith("seed.iso"))

    def test_spawn_detached_qemu_sets_windows_creationflags_and_posix_session(self) -> None:
        from polyctf.core import engine as engine_mod

        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "vm.log"
            captured: list[dict[str, object]] = []

            def fake_popen(cmd, **kwargs):
                captured.append(dict(kwargs))
                return mock.Mock(pid=9999)

            with (
                mock.patch("polyctf.core.engine.sys.platform", "win32"),
                mock.patch("polyctf.core.engine.subprocess.Popen", side_effect=fake_popen),
            ):
                proc = engine_mod._spawn_detached_qemu(["qemu-system-x86_64"], log_path)
            self.assertEqual(proc.pid, 9999)
            self.assertEqual(captured[-1]["stdin"], engine_mod.subprocess.DEVNULL)
            self.assertTrue(captured[-1]["close_fds"])
            self.assertIn("creationflags", captured[-1])
            self.assertNotEqual(captured[-1]["creationflags"], 0)

            with (
                mock.patch("polyctf.core.engine.sys.platform", "linux"),
                mock.patch("polyctf.core.engine.subprocess.Popen", side_effect=fake_popen),
            ):
                engine_mod._spawn_detached_qemu(["qemu-system-x86_64"], log_path)
            self.assertTrue(captured[-1]["start_new_session"])

    def test_windows_arena_client_without_port_skips_bogus_net1(self) -> None:
        from polyctf.core.hypervisor import VmLaunchSpec, build_qemu_cmd

        spec = VmLaunchSpec(
            track_id="attackbox",
            os_id="debian",
            overlay_path=Path("/tmp/ov.qcow2"),
            seed_path=Path("/tmp/seed.iso"),
            runtime_dir=Path("/tmp"),
            port_forwards={22: 2222},
            arena_socket=None,
            arena_role="client",
            arena_mode="unix",
        )
        with (
            mock.patch("polyctf.core.hypervisor.sys.platform", "win32"),
            mock.patch("polyctf.core.hypervisor._is_windows", return_value=True),
        ):
            cmd = build_qemu_cmd(spec, dry_run=True)
        self.assertFalse(any("socket,id=net1" in tok for tok in cmd))


if __name__ == "__main__":
    unittest.main()
