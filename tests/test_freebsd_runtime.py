"""Regression tests for FreeBSD bhyve, container helpers, and image discovery."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from polyctf.core import freebsd_bhyve, freebsd_containers, images
from polyctf.core.security import PolyCTFSecurityError


class TestFreeBSDBhyveHelpers(unittest.TestCase):
    def test_allocate_bridge_ip_skips_gateway_and_used(self) -> None:
        ip = freebsd_bhyve.allocate_bridge_ip("192.168.8.1", used_ips={"192.168.8.50", "192.168.8.51"})
        self.assertEqual(ip, "192.168.8.52")

    def test_build_bhyve_seed_iso_generates_valid_cidata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            iso = Path(tmp) / "seed.iso"
            out, backend = freebsd_bhyve.build_bhyve_seed_iso(
                dest_iso=iso,
                vm_name="polyctf-test-alpine",
                os_id="alpine",
                user="alpine",
                pubkey="ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAITest test@local",
                guest_ip="192.168.8.50",
                gateway_ip="192.168.8.1",
                flag_dir="/var/lib/polyctf/test",
                flag_files={"flag1.txt": "POLYCTF{abc}"},
                service_script="print('ok')\n",
            )
            self.assertTrue(out.is_file())
            self.assertGreater(out.stat().st_size, 0)
            self.assertTrue(bool(backend))

    def test_build_bhyve_seed_iso_freebsd_uses_runcmd_for_flags_and_service(self) -> None:
        captured: dict[str, bytes] = {}

        def fake_build_seed_iso(payloads, dest_iso):
            captured.update(payloads)
            dest_iso.write_bytes(b"iso")
            return (dest_iso, "pure-python")

        with tempfile.TemporaryDirectory() as tmp:
            iso = Path(tmp) / "seed.iso"
            with mock.patch.object(freebsd_bhyve, "build_seed_iso", side_effect=fake_build_seed_iso):
                out, backend = freebsd_bhyve.build_bhyve_seed_iso(
                    dest_iso=iso,
                    vm_name="polyctf-test-freebsd",
                    os_id="freebsd",
                    user="freebsd",
                    pubkey="ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAITest test@local",
                    guest_ip="192.168.8.50",
                    gateway_ip="192.168.8.1",
                    flag_dir="/var/lib/polyctf/sandbox-express",
                    flag_files={"flag1.txt": "POLYCTF{fbsd}"},
                    service_script='srv = HTTPServer(("127.0.0.1", port), Handler)\n',
                )
            self.assertTrue(out.is_file())
            self.assertEqual(backend, "pure-python")
            ud = captured["user-data"].decode("utf-8")
            self.assertIn("b64decode -r > /var/lib/polyctf/sandbox-express/flag1.txt", ud)
            self.assertIn("/opt/polyctf/app/server.py", ud)
            self.assertIn("/usr/local/bin", ud)

    def test_find_tail_reads_trailing_lines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "vm.log"
            log.write_text("\n".join(f"line-{i}" for i in range(30)), encoding="utf-8")
            tail = freebsd_bhyve.find_tail(log, max_lines=3)
            self.assertEqual(tail, "line-27\nline-28\nline-29")


class TestFreeBSDContainerHelpers(unittest.TestCase):
    def test_destroy_bastille_stops_and_confirms_yes(self) -> None:
        calls: list[tuple[list[str], str | None]] = []

        def fake_run(cmd, **kwargs):
            calls.append((list(cmd), kwargs.get("input")))
            return mock.Mock(returncode=0, stdout="", stderr="")

        with (
            mock.patch.object(freebsd_containers, "detect_priv_prefix", return_value=["sudo", "-n"]),
            mock.patch.object(freebsd_containers.shutil, "which", return_value="/usr/local/bin/bastille"),
            mock.patch.object(freebsd_containers.subprocess, "run", side_effect=fake_run),
        ):
            ok = freebsd_containers.destroy_freebsd_container("bastille", "polyctf-test-freebsd")
            self.assertTrue(ok)
            self.assertEqual(len(calls), 2)
            self.assertIn("stop", calls[0][0])
            self.assertIn("destroy", calls[1][0])
            self.assertEqual(calls[1][1], "y\n")

    def test_allocate_bastille_ip_skips_used(self) -> None:
        fake = mock.Mock(returncode=0, stdout="192.168.10.50\n192.168.10.51\n")
        with (
            mock.patch.object(freebsd_containers.shutil, "which", return_value="/usr/local/bin/bastille"),
            mock.patch.object(freebsd_containers.subprocess, "run", return_value=fake),
        ):
            ip = freebsd_containers.allocate_bastille_ip(["sudo", "-n"])
            self.assertEqual(ip, "192.168.10.52")


class TestImageDiscoveryAlpine325(unittest.TestCase):
    def test_resolve_latest_image_matches_alpine_325_filename(self) -> None:
        html = (
            '<a href="alpine-3.25.0-x86_64-cloudinit-r0.qcow2">a</a>'
            '<a href="alpine-3.25.1-x86_64-cloudinit-r0.qcow2">b</a>'
            '<a href="alpine-3.25.1-x86_64-cloudinit-metal-r0.qcow2">c</a>'
        )
        spec = images.resolve_latest_image("alpine", fetcher=lambda _url: html)
        self.assertTrue(spec.url.endswith("alpine-3.25.1-x86_64-cloudinit-r0.qcow2"))
        self.assertTrue(spec.checksum_url.endswith("alpine-3.25.1-x86_64-cloudinit-r0.qcow2.sha512"))

    def test_ensure_base_image_reuses_existing_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            img_dir = Path(tmp)
            target = images.base_image_path(img_dir, "alpine")
            target.write_bytes(b"0" * (2 * 1024 * 1024))
            resolved = images.ensure_base_image(img_dir, "alpine", allow_shell_cache=False)
            self.assertEqual(resolved, target)

    def test_disallowed_os_container_guard_freebsd_debian(self) -> None:
        from polyctf.core.attackbox import build_attackbox_plan

        with self.assertRaises(PolyCTFSecurityError):
            build_attackbox_plan("debian", "container", "freebsd", allow_system_containers=True)

    def test_download_verified_https_concurrent_two_threads(self) -> None:
        import hashlib
        import io
        import threading
        import time

        payload = b"polyctf-concurrent-download-payload" * 64
        digest = hashlib.sha512(payload).hexdigest()
        open_calls = 0
        calls_lock = threading.Lock()

        class _FakeResp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *args):
                self.close()

        class _FakeOpener:
            def open(self, url, timeout=60):
                nonlocal open_calls
                with calls_lock:
                    open_calls += 1
                time.sleep(0.05)
                return _FakeResp(payload)

        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "shared-base.qcow2"
            results: list[Path] = []
            errors: list[Exception] = []

            def worker():
                try:
                    out = images.download_verified_https(
                        "https://dl-cdn.alpinelinux.org/test.qcow2",
                        dest,
                        digest,
                        algo="sha512",
                        allowed_hosts=frozenset({"dl-cdn.alpinelinux.org"}),
                    )
                    results.append(out)
                except Exception as exc:
                    errors.append(exc)

            with mock.patch.object(images.urllib.request, "build_opener", return_value=_FakeOpener()):
                t1 = threading.Thread(target=worker)
                t2 = threading.Thread(target=worker)
                t1.start()
                t2.start()
                t1.join(timeout=5)
                t2.join(timeout=5)

            self.assertEqual(errors, [])
            self.assertEqual(len(results), 2)
            self.assertEqual(open_calls, 1)
            self.assertEqual(dest.read_bytes(), payload)

    def test_ssh_command_frictionless_no_x11(self) -> None:
        from polyctf.core.attackbox import format_attackbox_commands

        expected_null = "NUL" if os.name == "nt" else "/dev/null"
        ssh_cmd, _ = format_attackbox_commands(2222, "debian", "vm", "bhyve", "polyctf-attackbox-debian")
        self.assertIn("-o StrictHostKeyChecking=no", ssh_cmd)
        self.assertIn(f"-o UserKnownHostsFile={expected_null}", ssh_cmd)
        self.assertNotIn(" -X", ssh_cmd)

        fb_ssh = freebsd_bhyve.format_ssh_command("debian", "192.168.8.150", key_path=Path("/tmp/k"))
        self.assertIn("-o StrictHostKeyChecking=no", fb_ssh)
        self.assertIn("-o UserKnownHostsFile=/dev/null", fb_ssh)
        self.assertNotIn(" -X", fb_ssh)


if __name__ == "__main__":
    unittest.main()
