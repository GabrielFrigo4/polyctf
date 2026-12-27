"""Full-distro mirror allowlist and SSRF security tests."""

from __future__ import annotations

import unittest

from polyctf.core.catalog import ALLOWED_IMAGE_HOSTS, VM_OS_IDS
from polyctf.core.images import DEFAULT_IMAGE_CATALOG
from polyctf.core.security import PolyCTFSecurityError, validate_https_url


class TestSecurityMirrors(unittest.TestCase):
    """Verify HTTPS mirror allowlists across all 23 catalog OSes and Shell VM parity."""

    def test_all_catalog_oses_have_valid_primary_urls(self) -> None:
        for os_id in VM_OS_IDS:
            with self.subTest(os_id=os_id):
                self.assertIn(os_id, ALLOWED_IMAGE_HOSTS)
                spec = DEFAULT_IMAGE_CATALOG[os_id]
                allowed = ALLOWED_IMAGE_HOSTS[os_id]
                for field_url in (spec.discovery_url, spec.url, spec.checksum_url):
                    self.assertEqual(
                        validate_https_url(field_url, allowed_hosts=allowed),
                        field_url,
                    )

    def test_shell_vm_parity_and_regional_redirects_allowed(self) -> None:
        cases = [
            ("debian", "https://laotzu.ftp.acc.umu.se/images/cloud/trixie/latest/debian-13-genericcloud-amd64.qcow2"),
            ("debian", "https://debian.c3sl.ufpr.br/debian-cd/current/amd64/iso-cd/SHA256SUMS"),
            ("ubuntu", "https://cloud-images.ubuntu.com/releases/24.04/release/SHA256SUMS"),
            ("devuan", "https://files.devuan.org/devuan_excalibur/minimal-live/SHA256SUMS"),
            ("alpine", "https://cdn.alpinelinux.org/v3.23/releases/cloud/alpine.qcow2"),
            ("rocky", "https://dl.rockylinux.org/pub/rocky/10/images/x86_64/Rocky-10-GenericCloud.x86_64.qcow2"),
            ("almalinux", "https://mirror.almalinux.org/almalinux/10/cloud/x86_64/images/AlmaLinux-10-GenericCloud.qcow2"),
            ("fedora", "https://download-ib01.fedoraproject.org/pub/fedora/linux/releases/42/Cloud/x86_64/images/Fedora.qcow2"),
            ("fedora", "https://mirror.ufscar.br/fedora/linux/releases/42/Cloud/x86_64/images/Fedora.qcow2"),
            ("gentoo", "https://gentoo.c3sl.ufpr.br/releases/amd64/autobuilds/di-amd64-cloudinit.qcow2"),
            ("void", "https://repo-default.voidlinux.org/live/current/sha256sum.txt"),
            ("chimera", "https://repo.chimera-linux.org/live/latest/sha256sums.txt"),
            ("arch", "https://br.mirrors.cicku.me/archlinux/images/latest/Arch-Linux-x86_64-cloudimg.qcow2"),
            ("artix", "https://mirror3.artixlinux.org/iso/artix-base-openrc-20261102-x86_64.iso"),
            ("artix", "https://mirrors.dotsrc.org/artix-linux/iso/sha256sums"),
            ("kali", "https://kali.download/base-images/current/kali-linux-2026-live-amd64.iso"),
            ("freebsd", "https://download.freebsd.org/releases/VM-IMAGES/15.0-RELEASE/amd64/Latest/CHECKSUM.SHA256"),
            ("openbsd", "https://cdn.openbsd.org/pub/OpenBSD/7.7/amd64/SHA256"),
            ("netbsd", "https://ftp.netbsd.org/pub/NetBSD/images/10.1/SHA512"),
            ("omnios", "https://downloads.omnios.org/media/stable/omnios-r151054.iso"),
            ("amazonlinux", "https://d1234567890.cloudfront.net/al2023/os-images/al2023.qcow2"),
            ("oraclelinux", "https://a123.akamaized.net/oraclelinux/OL9.qcow2"),
            ("azurelinux", "https://release-assets.githubusercontent.com/azurelinux/azurelinux-3.0.vhdx"),
            ("flatcar", "https://stable.release.flatcar-linux.net/amd64-usr/current/flatcar_production_qemu_image.img.bz2"),
            ("talos", "https://objects.githubusercontent.com/siderolabs/talos/metal-amd64.iso"),
            ("windows", "https://go.microsoft.com/fwlink/p/?LinkID=2208844"),
            ("windows", "https://software.download.prss.microsoft.com/dbazure/Win11.iso"),
            ("windows", "https://fedorapeople.org/groups/virt/virtio-win/direct-downloads/stable-virtio/virtio-win.iso"),
        ]
        for os_id, url in cases:
            with self.subTest(os_id=os_id, url=url):
                self.assertEqual(
                    validate_https_url(url, allowed_hosts=ALLOWED_IMAGE_HOSTS[os_id]),
                    url,
                )

    def test_spoofed_untrusted_http_and_private_hosts_blocked(self) -> None:
        blocked = [
            "http://laotzu.ftp.acc.umu.se/images/cloud/trixie/latest/debian.qcow2",
            "https://evil.example.com/debian.qcow2",
            "https://evil-debian.org/debian.qcow2",
            "https://fakeftp.acc.umu.se.evil.com/debian.qcow2",
            "https://user:pass@cloud.debian.org/debian.qcow2",
            "https://127.0.0.1/debian.qcow2",
            "https://169.254.169.254/latest/meta-data/",
            "https://10.0.0.1/internal.qcow2",
            "https://metadata.internal/secret",
        ]
        for bad_url in blocked:
            with self.subTest(bad_url=bad_url):
                with self.assertRaises(PolyCTFSecurityError):
                    validate_https_url(bad_url, allowed_hosts=ALLOWED_IMAGE_HOSTS["debian"])


if __name__ == "__main__":
    unittest.main()
