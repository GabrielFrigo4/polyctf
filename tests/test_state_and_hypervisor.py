"""Unit tests for StateStore connection hygiene and cross-platform hypervisor probing."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
import warnings
from pathlib import Path, PurePosixPath
from unittest import mock

from polyctf.core import hypervisor
from polyctf.core.state import StateStore


class TestStateAndHypervisor(unittest.TestCase):
    """Verify deterministic SQLite closing, socket paths, ISA detection, and doctor probes."""

    def test_state_store_closes_connections_cleanly(self) -> None:
        """StateStore leaves no open sqlite3 handles or ResourceWarnings on cleanup."""
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ResourceWarning)
            with tempfile.TemporaryDirectory() as tmp:
                store = StateStore(Path(tmp) / "state.db")
                self.assertTrue(store.record_solve("pilot-01", "debian", 1, 100))
                self.assertTrue(store.is_level_solved("pilot-01", "debian", 1))
                self.assertEqual(store.total_score(), 100)
                self.assertEqual(len(store.get_solves("pilot-01")), 1)
                store.upsert_instance(
                    {
                        "track_id": "pilot-01",
                        "os_id": "debian",
                        "role": "target",
                        "runtime": "qemu",
                        "status": "dry-run",
                        "ports": {"22": 2222},
                    }
                )
                self.assertIsNotNone(store.get_instance("pilot-01", "debian"))
                self.assertEqual(len(store.list_instances("target")), 1)
                self.assertIsNone(store.get_attackbox_instance())
                self.assertEqual(store.reconcile_stale_pids(), [])
                store.register_imported_track("ext-01", "https://example.invalid/t", Path(tmp))
                store.delete_instance("pilot-01", "debian")
        res_warnings = [w for w in caught if issubclass(w.category, ResourceWarning)]
        self.assertEqual(res_warnings, [])

    def test_resolve_unix_socket_path_respects_sun_path_limit(self) -> None:
        """Short socket helper stays under 100 bytes using XDG_RUNTIME_DIR or /tmp fallback."""
        long_dir = Path("/very/long/" + "segment/" * 15 + "runtime")
        with mock.patch.dict(os.environ, {"XDG_RUNTIME_DIR": "/run/user/1000"}, clear=False):
            sock = hypervisor.resolve_unix_socket_path(long_dir, "polyctf-pilot-01-debian", "serial")
        self.assertLess(len(str(sock).encode("utf-8")), 100)
        self.assertIn("polyctf", str(sock))
        self.assertTrue(str(sock).endswith(".sock"))

        with mock.patch.dict(os.environ, {"XDG_RUNTIME_DIR": "/" + "x" * 110}, clear=False):
            fallback = hypervisor.resolve_unix_socket_path(long_dir, "polyctf-pilot-01-debian", "monitor")
        self.assertLess(len(str(fallback).encode("utf-8")), 100)
        self.assertTrue(str(fallback).endswith(".sock"))

    def test_build_qemu_cmd_windows_uses_tcp_loopback(self) -> None:
        """On Windows, serial, monitor, and arena use 127.0.0.1 TCP instead of Unix sockets."""
        long_runtime = Path(r"C:\Users\example\AppData\Local\Temp\very_long_dir\instances\pilot-01\debian")
        spec = hypervisor.VmLaunchSpec(
            track_id="pilot-01",
            os_id="debian",
            overlay_path=long_runtime / "overlay.qcow2",
            seed_path=long_runtime / "seed.iso",
            runtime_dir=long_runtime,
            port_forwards={22: 22022},
            arena_socket=long_runtime / "arena.sock",
            arena_role="client",
            arena_mode="unix",
        )
        with (
            mock.patch.object(hypervisor.sys, "platform", "win32"),
            mock.patch.object(hypervisor.os, "name", "nt"),
        ):
            cmd = hypervisor.build_qemu_cmd(spec, dry_run=True)
        serial_val = cmd[cmd.index("-serial") + 1]
        monitor_val = cmd[cmd.index("-monitor") + 1]
        self.assertRegex(serial_val, r"^tcp:127\.0\.0\.1:\d+,server=on,wait=off$")
        self.assertRegex(monitor_val, r"^tcp:127\.0\.0\.1:\d+,server=on,wait=off$")
        netdevs = [cmd[i + 1] for i, tok in enumerate(cmd) if tok == "-netdev"]
        self.assertTrue(any(n.startswith("socket,id=net1,connect=127.0.0.1:") for n in netdevs))

    def test_build_qemu_cmd_posix_uses_short_unix_socket(self) -> None:
        """On POSIX, serial and monitor use short hashed Unix socket paths (<100 bytes)."""
        long_runtime = Path("/tmp/" + "deep/" * 20 + "inst")
        spec = hypervisor.VmLaunchSpec(
            track_id="pilot-01",
            os_id="debian",
            overlay_path=long_runtime / "overlay.qcow2",
            seed_path=long_runtime / "seed.iso",
            runtime_dir=long_runtime,
            port_forwards={22: 22022},
        )
        with (
            mock.patch.object(hypervisor.sys, "platform", "linux"),
            mock.patch.object(hypervisor.os, "name", "posix"),
            mock.patch.object(hypervisor, "Path", PurePosixPath),
            mock.patch.dict(os.environ, {"XDG_RUNTIME_DIR": "/run/user/1000"}, clear=False),
        ):
            cmd = hypervisor.build_qemu_cmd(spec, dry_run=True)
        serial_val = cmd[cmd.index("-serial") + 1]
        monitor_val = cmd[cmd.index("-monitor") + 1]
        self.assertTrue(serial_val.startswith("unix:") and serial_val.endswith(",server,nowait"))
        self.assertTrue(monitor_val.startswith("unix:") and monitor_val.endswith(",server,nowait"))
        self.assertLess(len(serial_val.encode("utf-8")), 120)

    def test_detect_qemu_binary_dynamic_isa(self) -> None:
        """detect_qemu_binary maps host architectures to the matching QEMU binary."""
        self.assertEqual(hypervisor.detect_qemu_binary("x86_64"), "qemu-system-x86_64")
        self.assertEqual(hypervisor.detect_qemu_binary("AMD64"), "qemu-system-x86_64")
        self.assertEqual(hypervisor.detect_qemu_binary("aarch64"), "qemu-system-aarch64")
        self.assertEqual(hypervisor.detect_qemu_binary("arm64"), "qemu-system-aarch64")
        self.assertEqual(hypervisor.detect_qemu_binary("riscv64"), "qemu-system-riscv64")

    def test_doctor_probes_windows_whpx_hyperv_and_wsl(self) -> None:
        """On Windows, doctor probes QEMU+WHPX, Hyper-V, WSL2/wslc, Podman and Docker."""
        with (
            mock.patch.object(hypervisor.sys, "platform", "win32"),
            mock.patch.object(hypervisor.shutil, "which", side_effect=lambda b: f"/bin/{b}"),
            mock.patch.object(hypervisor.Path, "is_file", return_value=True),
            mock.patch.object(hypervisor, "_probe_qemu_accels", return_value={"whpx"}),
            mock.patch.object(hypervisor, "detect_host_accel", return_value=("whpx,kernel-irqchip=off", "max")),
        ):
            info = hypervisor.doctor()
        self.assertEqual(info["vm_driver"], "qemu-whpx")
        self.assertTrue(info["ready"])
        self.assertTrue(info["windows_virtualization"]["whpx_dll_present"])
        self.assertTrue(info["windows_virtualization"]["whpx_qemu_compiled"])
        self.assertTrue(info["windows_virtualization"]["wsl_available"])
        for tool in ("whpx", "hyperv", "wsl", "wslc", "podman", "docker"):
            self.assertIn(tool, info["runtimes"], tool)

    def test_doctor_probes_illumos_bhyve_and_zones(self) -> None:
        """On illumos/OmniOS, doctor uses native bhyve branded zones instead of Linux KVM."""
        present = {"bhyve", "zoneadm", "zadm"}
        with (
            mock.patch.object(hypervisor.sys, "platform", "sunos5"),
            mock.patch.object(
                hypervisor.shutil,
                "which",
                side_effect=lambda b: f"/usr/sbin/{b}" if b in present else None,
            ),
        ):
            info = hypervisor.doctor()
        self.assertEqual(info["vm_driver"], "bhyve")
        self.assertEqual(info["vm_runtime"], "bhyve")
        self.assertEqual(info["accel"], "bhyve")
        self.assertTrue(info["ready"])
        for tool in ("bhyve", "zoneadm", "zadm"):
            self.assertTrue(info["runtimes"][tool], tool)

    def test_doctor_probes_freebsd_bhyve_only(self) -> None:
        """On FreeBSD, doctor enforces bhyve and host-relevant jail/bastille runtimes without shell functions."""
        present = {"bhyve", "bastille", "jail"}
        with (
            mock.patch.object(hypervisor.sys, "platform", "freebsd15"),
            mock.patch.object(
                hypervisor.shutil,
                "which",
                side_effect=lambda b: f"/usr/sbin/{b}" if b in present else None,
            ),
        ):
            info = hypervisor.doctor()
        self.assertEqual(info["vm_driver"], "bhyve")
        self.assertEqual(info["vm_runtime"], "bhyve")
        self.assertEqual(info["accel"], "bhyve")
        self.assertTrue(info["ready"])
        for tool in ("bhyve", "bastille", "jail"):
            self.assertTrue(info["runtimes"][tool], tool)
        self.assertNotIn("lxc", info["runtimes"])
        self.assertNotIn("fbc", info["runtimes"])

    def test_ensure_unix_socket_dir_applies_0700(self) -> None:
        """The socket parent directory is created owner-only on POSIX."""
        with tempfile.TemporaryDirectory() as tmp:
            sock = Path(tmp) / "nested" / "a.sock"
            hypervisor.ensure_unix_socket_dir(sock)
            self.assertTrue(sock.parent.is_dir())
            if os.name == "posix":
                self.assertEqual(sock.parent.stat().st_mode & 0o777, 0o700)

    def test_build_qemu_cmd_creates_socket_dir_only_when_live_on_posix(self) -> None:
        """ensure_unix_socket_dir is skipped for dry-run and on Windows."""
        with tempfile.TemporaryDirectory() as tmp:
            rt = Path(tmp)
            spec = hypervisor.VmLaunchSpec(
                track_id="pilot-01",
                os_id="debian",
                overlay_path=rt / "o.qcow2",
                seed_path=rt / "s.iso",
                runtime_dir=rt,
                port_forwards={22: 22022},
            )
            with (
                mock.patch.object(hypervisor.sys, "platform", "linux"),
                mock.patch.object(hypervisor, "ensure_unix_socket_dir") as ensure,
            ):
                hypervisor.build_qemu_cmd(spec, dry_run=True)
                ensure.assert_not_called()
                with mock.patch.object(hypervisor, "_is_windows", return_value=True):
                    hypervisor.build_qemu_cmd(spec, dry_run=False)
                ensure.assert_not_called()
                with mock.patch.object(hypervisor, "_is_windows", return_value=False):
                    hypervisor.build_qemu_cmd(spec, dry_run=False)
                self.assertEqual(ensure.call_count, 2)

    def test_engine_socket_parity_with_hypervisor_and_windows_tcp(self) -> None:
        """Engine records the QEMU Unix sockets on POSIX and TCP endpoints without socat on Windows."""
        from polyctf.core import engine as engine_mod

        with tempfile.TemporaryDirectory() as tmp:
            eng = engine_mod.PolyCTFEngine(data_dir=Path(tmp))
            with (
                mock.patch.object(hypervisor.sys, "platform", "linux"),
                mock.patch.object(engine_mod, "_is_windows", return_value=False),
                mock.patch.object(hypervisor, "_is_windows", return_value=False),
            ):
                res = eng.up_vm("pilot-01", "debian", dry_run=True)
            cmd = res["qemu_cmd"]
            serial_val = cmd[cmd.index("-serial") + 1]
            monitor_val = cmd[cmd.index("-monitor") + 1]
            self.assertEqual(serial_val, f"unix:{res['serial_sock']},server,nowait")
            self.assertEqual(monitor_val, f"unix:{res['monitor_sock']},server,nowait")
            self.assertIn(f"UNIX-CONNECT:{res['serial_sock']}", res["console_command"])
            with (
                mock.patch.object(hypervisor.sys, "platform", "win32"),
                mock.patch.object(engine_mod, "build_seed_iso", return_value=(Path(tmp) / "seed.iso", "mock")),
                mock.patch.object(engine_mod, "detect_host_accel", return_value=("tcg", "max")),
                mock.patch.object(engine_mod, "_is_windows", return_value=True),
                mock.patch.object(hypervisor, "_is_windows", return_value=True),
            ):
                win = eng.up_vm("pilot-01", "debian", dry_run=True)
            self.assertRegex(win["serial_sock"], r"^127\.0\.0\.1:\d+$")
            self.assertRegex(win["monitor_sock"], r"^127\.0\.0\.1:\d+$")
            self.assertNotIn("socat", win["console_command"])
            self.assertNotIn("UNIX-CONNECT", win["console_command"])


if __name__ == "__main__":
    unittest.main()
