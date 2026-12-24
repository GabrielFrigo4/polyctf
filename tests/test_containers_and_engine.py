"""Tests for container runtime safety, engine WinSock env, AttackBox dry-run, and oneshot submit."""

from __future__ import annotations

import dataclasses
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from polyctf.core.containers import (
    ContainerLaunchSpec,
    _validate_bind_mount,
    build_container_cmd,
    ensure_incus_network,
    resolve_incus_image,
    run_container_cmd,
)
from polyctf.core.engine import PolyCTFEngine
from polyctf.core.security import PolyCTFSecurityError


class TestContainersAndEngine(unittest.TestCase):
    """Verify PCTF-02, PCTF-03, PCTF-W02, PCTF-W03, E2E-01, E2E-02, and oneshot submit."""

    def test_bind_mount_posix_normpath_blocks_windows_and_posix_etc(self) -> None:
        for bad in ("/", "/etc", "/etc/shadow", "/tmp/../etc/passwd", "C:\\etc", "C:\\etc\\shadow", "C:\\"):
            with self.assertRaises(PolyCTFSecurityError, msg=f"should block {bad}"):
                _validate_bind_mount(f"{bad}:/mnt/bad")

    def test_incus_network_fallback_and_dynamic_image_resolution(self) -> None:
        def fake_net(cmd, **kwargs):
            rc = 0 if cmd[-1] == "incusbr0" else 1
            return subprocess.CompletedProcess(cmd, rc, stdout="", stderr="")

        def fake_img(cmd, **kwargs):
            if "info" in cmd:
                return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="not found")
            return subprocess.CompletedProcess(
                cmd, 0, stdout="debian/bookworm\ndebian/trixie\ndebian/trixie/cloud\n", stderr=""
            )

        with mock.patch("shutil.which", return_value="/usr/bin/incus"):
            self.assertEqual(ensure_incus_network("polyctf-net", run_fn=fake_net), "incusbr0")
            self.assertEqual(resolve_incus_image("debian", run_fn=fake_img), "images:debian/trixie")

    def test_freebsd_prefers_shell_lxc_dispatcher_when_available(self) -> None:
        spec = ContainerLaunchSpec(
            name="polyctf-demo-devuan",
            track_id="s1-web-core",
            os_id="devuan",
            runtime="jail",
            host_os="freebsd",
        )
        with mock.patch("polyctf.core.containers.detect_container_host", return_value="freebsd"), mock.patch(
            "shutil.which", side_effect=lambda b: "/usr/local/bin/lxc" if b == "lxc" else None
        ):
            cmd = build_container_cmd(spec, allow_system_containers=True)
            self.assertEqual(cmd, ["lxc", "create", "polyctf-demo-devuan", "--distro", "devuan", "--none"])

    def test_run_container_cmd_wraps_errors_cleanly(self) -> None:
        with mock.patch(
            "subprocess.run",
            side_effect=subprocess.CalledProcessError(1, ["incus", "launch"], stderr="boom detail"),
        ):
            with self.assertRaises(RuntimeError) as ctx:
                run_container_cmd(["incus", "launch"])
            self.assertIn("boom detail", str(ctx.exception))

    def test_verify_track_preserves_windows_env_on_nt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            eng = PolyCTFEngine(data_dir=Path(tmp))
            track = eng.get_track("oneshot-ledgermind")
            captured: dict[str, str] = {}

            def fake_run(cmd, **kwargs):
                captured.update(kwargs.get("env", {}))
                return subprocess.CompletedProcess(cmd, 0, stdout="OK", stderr="")

            with mock.patch.object(eng, "get_track", return_value=track), mock.patch.object(os, "name", "nt"), mock.patch.dict(
                os.environ,
                {"SYSTEMROOT": r"C:\Windows", "WINDIR": r"C:\Windows", "TEMP": r"C:\Temp", "TMP": r"C:\Temp"},
                clear=False,
            ), mock.patch("polyctf.core.engine.subprocess.run", side_effect=fake_run):
                res = eng.verify_track("oneshot-ledgermind")
            self.assertTrue(res["passed"])
            for key in ("SYSTEMROOT", "WINDIR", "TEMP", "TMP"):
                self.assertIn(key, captured)

    def test_attackbox_dry_run_never_persists_active_true(self) -> None:
        """Ensure attackbox dry-run never persists an active instance on any host OS."""
        with tempfile.TemporaryDirectory() as tmp:
            eng = PolyCTFEngine(data_dir=Path(tmp))
            with mock.patch("polyctf.core.engine.detect_container_host", return_value="linux"):
                res = eng.attackbox_up("debian", mode="container", dry_run=True, allow_system_containers=True)
                self.assertEqual(res["status"], "dry-run")
                status = eng.attackbox_status()
            self.assertFalse(status["active"])
            self.assertIsNone(status["instance"])

    def test_submit_oneshot_ledgermind_accepts_diegetic_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            eng = PolyCTFEngine(data_dir=Path(tmp))
            res = eng.submit_flag(
                "oneshot-ledgermind",
                "debian",
                1,
                "LEDGER{real_active_users_0007_audit_ok}",
            )
            self.assertTrue(res["valid"])
            self.assertEqual(res["points"], 250)

    def test_bind_mount_blocks_secrets_and_allows_shared_dirs(self) -> None:
        """Sensitive HOME subpaths and the whole POLYCTF_HOME tree are blocked; ordinary dirs pass."""
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            data = Path(tmp) / "pctf"
            for sub in (".ssh", ".gnupg/x", ".aws", ".docker", ".kube", ".config/incus", ".local/share/keyrings", "labs/shared"):
                (home / sub).mkdir(parents=True)
            for sub in ("instances", "tracks"):
                (data / sub).mkdir(parents=True)
            (data / "secret.key").write_text("k", encoding="utf-8")
            (data / "state.db").write_text("d", encoding="utf-8")
            env = {"HOME": str(home), "POLYCTF_HOME": str(data)}
            with mock.patch.dict(os.environ, env):
                blocked = [
                    home,
                    home / ".ssh",
                    home / ".ssh" / "id",
                    home / ".gnupg" / "x",
                    home / ".aws",
                    home / ".docker",
                    home / ".kube",
                    home / ".config" / "incus",
                    home / ".local" / "share" / "keyrings",
                    data,
                    data / "secret.key",
                    data / "state.db",
                    data / "instances",
                    data / "tracks",
                    Path("/proc"),
                    Path("/sys"),
                    Path("/dev"),
                    Path("/run"),
                    Path("/var/run"),
                    Path("/root/.ssh"),
                ]
                for bad in blocked:
                    with self.assertRaises(PolyCTFSecurityError, msg=str(bad)):
                        _validate_bind_mount(f"{bad}:/mnt/x")
                _validate_bind_mount(f"{home / 'labs' / 'shared'}:/mnt/shared")

    def test_up_vm_and_debian64_fallback_honor_flag_prefix(self) -> None:
        """Dynamic flags use track.flag_prefix in up_vm and in the debian64 submit fallback."""
        from polyctf.core import engine as engine_mod
        from polyctf.core.flags import derive_flag

        with tempfile.TemporaryDirectory() as tmp:
            eng = PolyCTFEngine(data_dir=Path(tmp))
            track = dataclasses.replace(eng.get_track("pilot-01"), flag_prefix="CUSTOM")
            with (
                mock.patch.object(eng, "get_track", return_value=track),
                mock.patch.object(engine_mod, "generate_track_flags", wraps=engine_mod.generate_track_flags) as gen,
            ):
                eng.up_vm("pilot-01", "debian", dry_run=True)
                self.assertEqual(gen.call_args.kwargs.get("prefix"), "CUSTOM")
                legacy = derive_flag("pilot-01", "debian64", 1, eng.secret, prefix="CUSTOM")
                self.assertTrue(eng.submit_flag("pilot-01", "debian", 1, legacy)["valid"])


if __name__ == "__main__":
    unittest.main()
