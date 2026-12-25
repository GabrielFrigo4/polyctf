"""Matrix invariant tests for all 7 PolyCTF VM guest operating systems."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock
from unittest import mock

from polyctf.core.catalog import ALLOWED_IMAGE_HOSTS, VM_OS_IDS, normalize_os_id
from polyctf.core.hypervisor import VmLaunchSpec, build_qemu_cmd, detect_host_accel, deterministic_mac
from polyctf.core.images import get_image_spec
from polyctf.core.security import validate_https_url


class TestOSMatrix(unittest.TestCase):
    """Verify QEMU isolation, MAC uniqueness, image allowlists, and accel detection."""

    def test_all_seven_vm_oses_enforce_loopback_and_unique_mac(self) -> None:
        """Every VM OS builds a strict restrict=on 127.0.0.1 command with unique MAC."""
        expected = ("debian", "rocky", "alpine", "freebsd", "openbsd", "netbsd", "omnios")
        self.assertEqual(VM_OS_IDS, expected)
        macs: set[str] = set()
        with tempfile.TemporaryDirectory() as tmp:
            runtime = Path(tmp)
            for os_id in VM_OS_IDS:
                with self.subTest(os_id=os_id):
                    spec_img = get_image_spec(os_id)
                    validate_https_url(spec_img.discovery_url, allowed_hosts=ALLOWED_IMAGE_HOSTS[os_id])
                    vm = VmLaunchSpec(
                        track_id="pilot-01",
                        os_id=os_id,
                        overlay_path=runtime / f"{os_id}.qcow2",
                        seed_path=runtime / f"{os_id}.iso",
                        runtime_dir=runtime,
                        port_forwards={22: 22200 + len(macs)},
                        uefi_required=spec_img.uefi_required,
                    )
                    with mock.patch("sys.platform", "linux"):
                        cmd = build_qemu_cmd(vm, dry_run=True)
                    joined = " ".join(cmd)
                    self.assertIn("restrict=on", joined)
                    self.assertIn("hostfwd=tcp:127.0.0.1:", joined)
                    self.assertNotIn("hostfwd=tcp::", joined)
                    mac = deterministic_mac("pilot-01", os_id)
                    self.assertNotIn(mac, macs)
                    macs.add(mac)
        self.assertEqual(len(macs), 7)

    def test_legacy_debian64_alias_normalizes(self) -> None:
        """Legacy debian64 identifier maps canonically to debian."""
        self.assertEqual(normalize_os_id("debian64"), "debian")

    def test_detect_host_accel_cross_platform_matrix(self) -> None:
        """detect_host_accel selects KVM/HVF/WHPX/NVMM or safely falls back to TCG."""
        cases = (
            ("linux", "x86_64", {"kvm", "tcg"}, True, "kvm"),
            ("linux", "x86_64", {"tcg"}, False, "unavailable"),
            ("darwin", "x86_64", {"hvf", "tcg"}, False, "hvf"),
            ("darwin", "arm64", {"hvf", "tcg"}, False, "hvf"),
            ("win32", "AMD64", {"whpx", "tcg"}, False, "whpx,kernel-irqchip=off"),
            ("netbsd10", "amd64", {"nvmm", "tcg"}, True, "nvmm"),
            ("freebsd15", "amd64", set(), False, "unavailable"),
            ("openbsd7", "amd64", set(), False, "unavailable"),
        )
        for plat, arch, accels, dev_ok, expected_accel in cases:
            with self.subTest(plat=plat, arch=arch, dev_ok=dev_ok):
                with (
                    mock.patch("polyctf.core.hypervisor.sys.platform", plat),
                    mock.patch("polyctf.core.hypervisor.platform.machine", return_value=arch),
                    mock.patch("polyctf.core.hypervisor._probe_qemu_accels", return_value=accels),
                    mock.patch("polyctf.core.hypervisor.os.path.exists", return_value=dev_ok),
                    mock.patch("polyctf.core.hypervisor.os.access", return_value=dev_ok),
                ):
                    accel, _ = detect_host_accel()
                    self.assertEqual(accel, expected_accel)


if __name__ == "__main__":
    unittest.main()
