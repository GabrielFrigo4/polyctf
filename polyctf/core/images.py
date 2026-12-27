"""Dynamic base image catalog, verified HTTPS download, and CoW overlay manager."""

from __future__ import annotations

import hashlib
import hmac
import json
import lzma
import tempfile
import threading
import os
import re
import shutil
import subprocess
import urllib.request
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from polyctf.core.catalog import ALLOWED_IMAGE_HOSTS, normalize_os_id
from polyctf.core.security import (
    PolyCTFSecurityError,
    ensure_within,
    validate_hex_digest,
    validate_https_url,
)

HEX_RE = re.compile(r"^[0-9a-f]+$")
SAFE_FILENAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,160}$")
DEVUAN_MIRRORS: tuple[str, ...] = (
    "https://deb.devuan.org/merged",
    "https://pkgmaster.devuan.org/merged",
)


@dataclass(frozen=True)
class ImageSpec:
    """Metadata describing an official minimal base image for a guest OS."""

    os_id: str
    display_name: str
    discovery_url: str
    url: str
    checksum_url: str
    checksum_algo: str
    filename: str
    compressed_ext: str
    uefi_required: bool
    cloudinit_impl: str
    default_user: str
    hardcore: bool = False
    resolved_version: str = "latest"
    pin_kernel: str = ""
    pin_image_url: str = ""
    isa_variant: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Serialize ImageSpec to a JSON-compatible dictionary."""
        return asdict(self)


@dataclass(frozen=True)
class ResolutionPolicy:
    """Declarative dynamic-latest and pinning policy for a first-class OS."""

    strategy: str
    default_isa: str = "x86-64-v1"
    alt_isa_variants: tuple[str, ...] = ()
    pinned_fields: tuple[str, ...] = ("version", "kernel", "image_url", "iso_path")
    release_url_template: str = ""


LATEST_RESOLUTION_POLICIES: dict[str, ResolutionPolicy] = {
    "windows": ResolutionPolicy("byo_local", "x86-64-v2"),
    "ubuntu": ResolutionPolicy("dir_index", "x86-64-v1", release_url_template="https://cloud-images.ubuntu.com/releases/{version}/release/"),
    "debian": ResolutionPolicy("release_file", "x86-64-v1"),
    "devuan": ResolutionPolicy("release_file", "x86-64-v1"),
    "alpine": ResolutionPolicy("dir_index", "x86-64-v1"),
    "rocky": ResolutionPolicy("dir_index", "x86-64-v3"),
    "almalinux": ResolutionPolicy("dir_index", "x86-64-v3", ("x86_64_v2",)),
    "fedora": ResolutionPolicy("dir_index", "x86-64-v1"),
    "gentoo": ResolutionPolicy("release_file", "x86-64-v1"),
    "void": ResolutionPolicy("dir_index", "x86-64-v1"),
    "chimera": ResolutionPolicy("dir_index", "x86-64-v1"),
    "arch": ResolutionPolicy("dir_index", "x86-64-v1"),
    "artix": ResolutionPolicy("dir_index", "x86-64-v1"),
    "freebsd": ResolutionPolicy("dir_index", "x86-64-v1"),
    "openbsd": ResolutionPolicy("dir_index", "x86-64-v1"),
    "netbsd": ResolutionPolicy("dir_index", "x86-64-v1"),
    "omnios": ResolutionPolicy("dir_index", "x86-64-v1"),
    "kali": ResolutionPolicy("dir_index", "x86-64-v1"),
    "amazonlinux": ResolutionPolicy("dir_index", "x86-64-v2"),
    "oraclelinux": ResolutionPolicy("dir_index", "x86-64-v3"),
    "azurelinux": ResolutionPolicy("github_release", "x86-64-v1"),
    "flatcar": ResolutionPolicy("dir_index", "x86-64-v1"),
    "talos": ResolutionPolicy("github_release", "x86-64-v1"),
}


DEFAULT_IMAGE_CATALOG: dict[str, ImageSpec] = {
    "debian": ImageSpec(
        os_id="debian",
        display_name="Debian (genericcloud)",
        discovery_url="https://deb.debian.org/debian/dists/stable/Release",
        url="https://cloud.debian.org/images/cloud/stable/latest/",
        checksum_url="https://cloud.debian.org/images/cloud/stable/latest/SHA512SUMS",
        checksum_algo="sha512",
        filename="debian-base.qcow2",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="cloud-init",
        default_user="debian",
    ),
    "rocky": ImageSpec(
        os_id="rocky",
        display_name="Rocky Linux (GenericCloud)",
        discovery_url="https://dl.rockylinux.org/pub/rocky/",
        url="https://dl.rockylinux.org/pub/rocky/",
        checksum_url="https://dl.rockylinux.org/pub/rocky/",
        checksum_algo="sha256",
        filename="rocky-base.qcow2",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="cloud-init",
        default_user="rocky",
    ),
    "alpine": ImageSpec(
        os_id="alpine",
        display_name="Alpine Linux (NoCloud)",
        discovery_url="https://dl-cdn.alpinelinux.org/alpine/latest-stable/releases/x86_64/",
        url="https://dl-cdn.alpinelinux.org/alpine/latest-stable/releases/cloud/",
        checksum_url="https://dl-cdn.alpinelinux.org/alpine/latest-stable/releases/cloud/",
        checksum_algo="sha512",
        filename="alpine-base.qcow2",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="cloud-init",
        default_user="alpine",
    ),
    "freebsd": ImageSpec(
        os_id="freebsd",
        display_name="FreeBSD (BASIC-CLOUDINIT)",
        discovery_url="https://download.freebsd.org/releases/VM-IMAGES/",
        url="https://download.freebsd.org/releases/VM-IMAGES/",
        checksum_url="https://download.freebsd.org/releases/VM-IMAGES/",
        checksum_algo="sha512",
        filename="freebsd-base.qcow2",
        compressed_ext=".xz",
        uefi_required=True,
        cloudinit_impl="nuageinit",
        default_user="freebsd",
    ),
    "openbsd": ImageSpec(
        os_id="openbsd",
        display_name="OpenBSD (Hardcore Mode)",
        discovery_url="https://cdn.openbsd.org/pub/OpenBSD/",
        url="https://cdn.openbsd.org/pub/OpenBSD/",
        checksum_url="https://cdn.openbsd.org/pub/OpenBSD/",
        checksum_algo="sha256",
        filename="openbsd-base.qcow2",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="serial-bootstrap",
        default_user="openbsd",
        hardcore=True,
    ),
    "netbsd": ImageSpec(
        os_id="netbsd",
        display_name="NetBSD (Live/Install Image)",
        discovery_url="https://cdn.netbsd.org/pub/NetBSD/images/",
        url="https://cdn.netbsd.org/pub/NetBSD/images/",
        checksum_url="https://cdn.netbsd.org/pub/NetBSD/images/",
        checksum_algo="sha512",
        filename="netbsd-base.qcow2",
        compressed_ext=".gz",
        uefi_required=False,
        cloudinit_impl="serial-bootstrap",
        default_user="netbsd",
    ),
    "omnios": ImageSpec(
        os_id="omnios",
        display_name="OmniOS (illumos Cloud)",
        discovery_url="https://downloads.omnios.org/media/stable/",
        url="https://downloads.omnios.org/media/stable/",
        checksum_url="https://downloads.omnios.org/media/stable/",
        checksum_algo="sha256",
        filename="omnios-base.qcow2",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="cloud-init",
        default_user="omnios",
    ),
    "devuan": ImageSpec(
        os_id="devuan",
        display_name="Devuan (Container/AttackBox)",
        discovery_url="https://deb.devuan.org/merged/dists/stable/Release",
        url="https://deb.devuan.org/merged/",
        checksum_url="https://deb.devuan.org/merged/dists/stable/Release",
        checksum_algo="sha256",
        filename="devuan-rootfs.tar.gz",
        compressed_ext=".gz",
        uefi_required=False,
        cloudinit_impl="container",
        default_user="devuan",
    ),
    "windows": ImageSpec(
        os_id="windows",
        display_name="Windows (Local/BYO Image)",
        discovery_url="https://www.microsoft.com/software-download/",
        url="https://www.microsoft.com/software-download/",
        checksum_url="https://www.microsoft.com/software-download/",
        checksum_algo="sha256",
        filename="windows-base.qcow2",
        compressed_ext="",
        uefi_required=True,
        cloudinit_impl="windows-scm",
        default_user="Administrator",
    ),
    "ubuntu": ImageSpec(
        os_id="ubuntu",
        display_name="Ubuntu (Cloud Image)",
        discovery_url="https://cloud-images.ubuntu.com/releases/",
        url="https://cloud-images.ubuntu.com/releases/",
        checksum_url="https://cloud-images.ubuntu.com/releases/",
        checksum_algo="sha256",
        filename="ubuntu-base.qcow2",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="cloud-init",
        default_user="ubuntu",
    ),
    "almalinux": ImageSpec(
        os_id="almalinux",
        display_name="AlmaLinux (GenericCloud)",
        discovery_url="https://repo.almalinux.org/almalinux/",
        url="https://repo.almalinux.org/almalinux/",
        checksum_url="https://repo.almalinux.org/almalinux/",
        checksum_algo="sha256",
        filename="almalinux-base.qcow2",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="cloud-init",
        default_user="almalinux",
    ),
    "fedora": ImageSpec(
        os_id="fedora",
        display_name="Fedora Cloud Base",
        discovery_url="https://dl.fedoraproject.org/pub/fedora/linux/releases/",
        url="https://dl.fedoraproject.org/pub/fedora/linux/releases/",
        checksum_url="https://dl.fedoraproject.org/pub/fedora/linux/releases/",
        checksum_algo="sha256",
        filename="fedora-base.qcow2",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="cloud-init",
        default_user="fedora",
    ),
    "gentoo": ImageSpec(
        os_id="gentoo",
        display_name="Gentoo Linux (Cloud-Init OpenRC)",
        discovery_url="https://distfiles.gentoo.org/releases/amd64/autobuilds/latest-di-amd64-cloudinit.txt",
        url="https://distfiles.gentoo.org/releases/amd64/autobuilds/",
        checksum_url="https://distfiles.gentoo.org/releases/amd64/autobuilds/",
        checksum_algo="sha256",
        filename="gentoo-base.qcow2",
        compressed_ext="",
        uefi_required=True,
        cloudinit_impl="cloud-init",
        default_user="gentoo",
    ),
    "void": ImageSpec(
        os_id="void",
        display_name="Void Linux (runit)",
        discovery_url="https://repo-default.voidlinux.org/live/current/",
        url="https://repo-default.voidlinux.org/live/current/",
        checksum_url="https://repo-default.voidlinux.org/live/current/sha256sum.txt",
        checksum_algo="sha256",
        filename="void-base.iso",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="iso-bootstrap",
        default_user="void",
    ),
    "chimera": ImageSpec(
        os_id="chimera",
        display_name="Chimera Linux (dinit / FreeBSD userland)",
        discovery_url="https://repo.chimera-linux.org/live/latest/",
        url="https://repo.chimera-linux.org/live/latest/",
        checksum_url="https://repo.chimera-linux.org/live/latest/sha256sums.txt",
        checksum_algo="sha256",
        filename="chimera-base.iso",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="iso-bootstrap",
        default_user="chimera",
    ),
    "arch": ImageSpec(
        os_id="arch",
        display_name="Arch Linux (Cloud Image)",
        discovery_url="https://geo.mirror.pkgbuild.com/images/",
        url="https://geo.mirror.pkgbuild.com/images/",
        checksum_url="https://geo.mirror.pkgbuild.com/images/",
        checksum_algo="sha256",
        filename="arch-base.qcow2",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="cloud-init",
        default_user="arch",
    ),
    "artix": ImageSpec(
        os_id="artix",
        display_name="Artix Linux (Non-systemd)",
        discovery_url="https://iso.artixlinux.org/iso/",
        url="https://iso.artixlinux.org/iso/",
        checksum_url="https://iso.artixlinux.org/iso/",
        checksum_algo="sha256",
        filename="artix-base.qcow2",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="container",
        default_user="artix",
    ),
    "kali": ImageSpec(
        os_id="kali",
        display_name="Kali Linux (AttackBox)",
        discovery_url="https://cdimage.kali.org/current/",
        url="https://cdimage.kali.org/current/",
        checksum_url="https://cdimage.kali.org/current/",
        checksum_algo="sha256",
        filename="kali-base.qcow2",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="container",
        default_user="kali",
    ),
    "amazonlinux": ImageSpec(
        os_id="amazonlinux",
        display_name="Amazon Linux (Target)",
        discovery_url="https://cdn.amazonlinux.com/al2023/os-images/",
        url="https://cdn.amazonlinux.com/al2023/os-images/",
        checksum_url="https://cdn.amazonlinux.com/al2023/os-images/",
        checksum_algo="sha256",
        filename="amazonlinux-base.qcow2",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="cloud-init",
        default_user="ec2-user",
    ),
    "oraclelinux": ImageSpec(
        os_id="oraclelinux",
        display_name="Oracle Linux (Target)",
        discovery_url="https://yum.oracle.com/oracle-linux-templates.html",
        url="https://yum.oracle.com/oracle-linux-templates.html",
        checksum_url="https://yum.oracle.com/oracle-linux-templates.html",
        checksum_algo="sha256",
        filename="oraclelinux-base.qcow2",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="cloud-init",
        default_user="opc",
    ),
    "azurelinux": ImageSpec(
        os_id="azurelinux",
        display_name="Azure Linux (Target)",
        discovery_url="https://github.com/microsoft/azurelinux/releases",
        url="https://github.com/microsoft/azurelinux/releases",
        checksum_url="https://github.com/microsoft/azurelinux/releases",
        checksum_algo="sha256",
        filename="azurelinux-base.qcow2",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="container",
        default_user="azureuser",
    ),
    "flatcar": ImageSpec(
        os_id="flatcar",
        display_name="Flatcar Container Linux (Target)",
        discovery_url="https://stable.release.flatcar-linux.net/amd64-usr/current/",
        url="https://stable.release.flatcar-linux.net/amd64-usr/current/",
        checksum_url="https://stable.release.flatcar-linux.net/amd64-usr/current/",
        checksum_algo="sha256",
        filename="flatcar-base.qcow2",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="cloud-init",
        default_user="core",
    ),
    "talos": ImageSpec(
        os_id="talos",
        display_name="Talos Linux (Target)",
        discovery_url="https://github.com/siderolabs/talos/releases",
        url="https://github.com/siderolabs/talos/releases",
        checksum_url="https://github.com/siderolabs/talos/releases",
        checksum_algo="sha256",
        filename="talos-base.qcow2",
        compressed_ext="",
        uefi_required=True,
        cloudinit_impl="container",
        default_user="talos",
    ),
}


def version_key(raw: str) -> tuple[int, ...]:
    """Return a tuple of integer components for natural version sorting."""
    nums = re.findall(r"[0-9]+", raw)
    return tuple(int(part) for part in nums) if nums else (0,)


def _validate_safe_filename(name: str) -> str:
    if not SAFE_FILENAME_RE.fullmatch(name) or ".." in name:
        raise PolyCTFSecurityError(f"Unsafe remote artifact filename: {name!r}")
    return name


def _validate_allowed_url(url: str, os_id: str) -> str:
    safe_url = validate_https_url(url)
    allowed = ALLOWED_IMAGE_HOSTS.get(os_id)
    if allowed:
        hostname = (urlparse(safe_url).hostname or "").lower()
        if hostname not in allowed:
            raise PolyCTFSecurityError(
                f"Disallowed host {hostname!r} for OS {os_id!r}"
            )
    return safe_url


class _HttpsOnlyRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Block HTTP protocol downgrades and off-allowlist redirects."""

    def __init__(self, allowed_hosts: frozenset[str] | None = None) -> None:
        super().__init__()
        self._allowed_hosts = allowed_hosts

    def redirect_request(
        self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str
    ) -> Any:
        safe_url = validate_https_url(newurl, allowed_hosts=self._allowed_hosts)
        return super().redirect_request(req, fp, code, msg, headers, safe_url)


def _default_fetcher(url: str, allowed_hosts: frozenset[str] | None = None) -> str:
    safe_url = validate_https_url(url, allowed_hosts=allowed_hosts)
    opener = urllib.request.build_opener(_HttpsOnlyRedirectHandler(allowed_hosts))
    with opener.open(safe_url, timeout=15) as resp:
        return resp.read().decode("utf-8", errors="replace")


def resolve_devuan_mirror(
    fetcher: Callable[[str], str] | None = None,
) -> str:
    """Return the first reachable HTTPS Devuan mirror from ``DEVUAN_MIRRORS``."""
    allowed = ALLOWED_IMAGE_HOSTS.get("devuan")
    probe = fetcher or (lambda u: _default_fetcher(u, allowed))
    last_err: Exception | None = None
    for base_url in DEVUAN_MIRRORS:
        safe_base = validate_https_url(base_url, allowed_hosts=allowed)
        release_url = validate_https_url(f"{safe_base}/dists/stable/Release", allowed_hosts=allowed)
        try:
            probe(release_url)
            return safe_base
        except (OSError, ValueError) as exc:
            last_err = exc
    raise ValueError(f"All Devuan mirrors failed: {last_err}")


def apply_image_pin(
    spec: ImageSpec,
    *,
    version: str | None = None,
    kernel: str | None = None,
    image_url: str | None = None,
    iso_path: str | None = None,
    isa_variant: str | None = None,
) -> ImageSpec:
    """Apply optional explicit version, kernel, URL, ISO, or ISA variant pins to an ImageSpec."""
    updates: dict[str, Any] = {}
    if version:
        updates["resolved_version"] = version.strip()
    if kernel:
        updates["pin_kernel"] = kernel.strip()
    if image_url:
        safe_url = _validate_allowed_url(image_url.strip(), spec.os_id)
        updates["url"] = safe_url
        updates["pin_image_url"] = safe_url
    if iso_path:
        updates["filename"] = str(iso_path).strip()
    if isa_variant:
        policy = LATEST_RESOLUTION_POLICIES.get(spec.os_id)
        allowed_variants = (policy.default_isa, *policy.alt_isa_variants) if policy else ()
        if allowed_variants and isa_variant not in allowed_variants:
            raise ValueError(f"Unsupported ISA variant {isa_variant!r} for {spec.os_id}")
        updates["isa_variant"] = isa_variant
    return ImageSpec(**{**spec.to_dict(), **updates}) if updates else spec


def _resolve_almalinux(
    base_spec: ImageSpec,
    body: str,
    *,
    cpu_v3: bool = True,
    isa_variant: str | None = None,
) -> ImageSpec:
    majors = sorted({int(m) for m in re.findall(r'href="([0-9]+)/"', body)})
    if not majors:
        raise ValueError("Unable to discover AlmaLinux major releases")
    major = max(majors)
    selected_isa = isa_variant or ("x86-64-v3" if cpu_v3 else "x86_64_v2")
    arch_dir = "x86_64_v2" if selected_isa == "x86_64_v2" and major >= 10 else "x86_64"
    suffix = "x86_64_v2" if arch_dir == "x86_64_v2" else "x86_64"
    artifact = _validate_safe_filename(f"AlmaLinux-{major}-GenericCloud-latest.{suffix}.qcow2")
    dir_url = f"https://repo.almalinux.org/almalinux/{major}/cloud/{arch_dir}/images"
    return ImageSpec(
        **{
            **base_spec.to_dict(),
            "url": _validate_allowed_url(f"{dir_url}/{artifact}", "almalinux"),
            "checksum_url": _validate_allowed_url(f"{dir_url}/CHECKSUM", "almalinux"),
            "resolved_version": str(major),
            "isa_variant": selected_isa,
        }
    )


def resolve_latest_image(
    os_id: str,
    fetcher: Callable[[str], str] | None = None,
    cpu_v3: bool = True,
    *,
    version: str | None = None,
    kernel: str | None = None,
    image_url: str | None = None,
    iso_path: str | None = None,
    isa_variant: str | None = None,
) -> ImageSpec:
    """Dynamically resolve the latest official image URL and version for os_id with optional pinning."""
    clean_os = normalize_os_id(os_id)
    base_spec = get_image_spec(clean_os)
    if image_url or iso_path:
        return apply_image_pin(
            base_spec,
            version=version,
            kernel=kernel,
            image_url=image_url,
            iso_path=iso_path,
            isa_variant=isa_variant,
        )
    allowed = ALLOWED_IMAGE_HOSTS.get(clean_os)
    fetch = fetcher or (lambda url: _default_fetcher(url, allowed))
    discovery = _validate_allowed_url(base_spec.discovery_url, clean_os)

    if clean_os == "debian":
        body = fetch(discovery)
        codename_match = re.search(r"^Codename:\s+([a-z0-9-]+)", body, re.MULTILINE)
        version_match = re.search(r"^Version:\s+([0-9]+)", body, re.MULTILINE)
        if not codename_match or not version_match:
            raise ValueError("Unable to parse Debian stable Release metadata")
        codename = codename_match.group(1)
        major = version_match.group(1)
        artifact = _validate_safe_filename(f"debian-{major}-genericcloud-amd64.qcow2")
        dir_url = f"https://cloud.debian.org/images/cloud/{codename}/latest"
        return ImageSpec(
            **{
                **base_spec.to_dict(),
                "url": _validate_allowed_url(f"{dir_url}/{artifact}", clean_os),
                "checksum_url": _validate_allowed_url(f"{dir_url}/SHA512SUMS", clean_os),
                "resolved_version": f"{major}-{codename}",
            }
        )

    if clean_os == "rocky":
        body = fetch(discovery)
        majors = sorted({int(m) for m in re.findall(r'href="([0-9]+)/"', body)})
        if not majors:
            raise ValueError("Unable to discover Rocky Linux major releases")
        if not cpu_v3:
            candidates = [m for m in majors if m < 10]
            if not candidates:
                raise ValueError("No pre-v3 Rocky Linux release available for host CPU")
            major = max(candidates)
        else:
            major = max(majors)
        artifact = _validate_safe_filename(f"Rocky-{major}-GenericCloud-Base.latest.x86_64.qcow2")
        dir_url = f"https://dl.rockylinux.org/pub/rocky/{major}/images/x86_64"
        return ImageSpec(
            **{
                **base_spec.to_dict(),
                "url": _validate_allowed_url(f"{dir_url}/{artifact}", clean_os),
                "checksum_url": _validate_allowed_url(f"{dir_url}/{artifact}.CHECKSUM", clean_os),
                "resolved_version": str(major),
            }
        )

    if clean_os == "alpine":
        cloud_dir = "https://dl-cdn.alpinelinux.org/alpine/latest-stable/releases/cloud/"
        body = fetch(_validate_allowed_url(cloud_dir, clean_os))
        patterns = (
            r"(?<![A-Za-z0-9_])alpine-([0-9]+\.[0-9]+\.[0-9]+)-x86_64-cloudinit-r[0-9]+\.qcow2",
            r"nocloud_alpine-([0-9]+\.[0-9]+\.[0-9]+)-x86_64-bios-cloudinit-(?:r|metal-r)[0-9]+\.qcow2",
        )
        matches: list[str] = []
        for pattern in patterns:
            found = sorted(
                set(m.group(0) for m in re.finditer(pattern, body)),
                key=version_key,
            )
            if found:
                matches = found
                break
        if not matches:
            index_body = fetch(discovery)
            ver_matches = re.findall(r"alpine-minirootfs-([0-9]+\.[0-9]+\.[0-9]+)-x86_64\.tar\.gz", index_body)
            if not ver_matches:
                raise ValueError("Unable to discover latest Alpine cloud image")
            latest_ver = max(set(ver_matches), key=version_key)
            branch = ".".join(latest_ver.split(".")[:2])
            cloud_dir = f"https://dl-cdn.alpinelinux.org/alpine/v{branch}/releases/cloud/"
            artifact = _validate_safe_filename(
                f"nocloud_alpine-{latest_ver}-x86_64-bios-cloudinit-metal-r0.qcow2"
            )
            return ImageSpec(
                **{
                    **base_spec.to_dict(),
                    "url": _validate_allowed_url(f"{cloud_dir}{artifact}", clean_os),
                    "checksum_url": _validate_allowed_url(f"{cloud_dir}{artifact}.sha512", clean_os),
                    "resolved_version": latest_ver,
                }
            )
        artifact = _validate_safe_filename(matches[-1])
        ver_match = re.search(r"([0-9]+\.[0-9]+\.[0-9]+)", artifact)
        resolved = ver_match.group(1) if ver_match else "latest"
        return ImageSpec(
            **{
                **base_spec.to_dict(),
                "url": _validate_allowed_url(f"{cloud_dir}{artifact}", clean_os),
                "checksum_url": _validate_allowed_url(f"{cloud_dir}{artifact}.sha512", clean_os),
                "resolved_version": resolved,
            }
        )

    if clean_os == "freebsd":
        body = fetch(discovery)
        releases = sorted(
            set(re.findall(r'href="([0-9]+\.[0-9]+-RELEASE)/"', body)),
            key=version_key,
        )
        if not releases:
            raise ValueError("Unable to discover FreeBSD VM-IMAGES release")
        latest_rel = releases[-1]
        artifact = _validate_safe_filename(
            f"FreeBSD-{latest_rel}-amd64-BASIC-CLOUDINIT-ufs.qcow2.xz"
        )
        dir_url = f"https://download.freebsd.org/releases/VM-IMAGES/{latest_rel}/amd64/Latest"
        return ImageSpec(
            **{
                **base_spec.to_dict(),
                "url": _validate_allowed_url(f"{dir_url}/{artifact}", clean_os),
                "checksum_url": _validate_allowed_url(f"{dir_url}/CHECKSUM.SHA512", clean_os),
                "resolved_version": latest_rel,
            }
        )

    if clean_os == "openbsd":
        body = fetch(discovery)
        releases = sorted(
            set(re.findall(r'href="([0-9]+\.[0-9]+)/"', body)),
            key=version_key,
        )
        if not releases:
            raise ValueError("Unable to discover OpenBSD release directory")
        latest_rel = releases[-1]
        short_ver = latest_rel.replace(".", "")
        artifact = _validate_safe_filename(f"install{short_ver}.img")
        dir_url = f"https://cdn.openbsd.org/pub/OpenBSD/{latest_rel}/amd64"
        return ImageSpec(
            **{
                **base_spec.to_dict(),
                "url": _validate_allowed_url(f"{dir_url}/{artifact}", clean_os),
                "checksum_url": _validate_allowed_url(f"{dir_url}/SHA256.sig", clean_os),
                "resolved_version": latest_rel,
            }
        )

    if clean_os == "netbsd":
        body = fetch(discovery)
        releases = sorted(
            set(re.findall(r'href="([0-9]+\.[0-9]+)/"', body)),
            key=version_key,
        )
        if not releases:
            raise ValueError("Unable to discover NetBSD release directory")
        latest_rel = releases[-1]
        artifact = _validate_safe_filename(f"NetBSD-{latest_rel}-amd64-live.img.gz")
        dir_url = f"https://cdn.netbsd.org/pub/NetBSD/images/{latest_rel}"
        return ImageSpec(
            **{
                **base_spec.to_dict(),
                "url": _validate_allowed_url(f"{dir_url}/{artifact}", clean_os),
                "checksum_url": _validate_allowed_url(f"{dir_url}/SHA512", clean_os),
                "resolved_version": latest_rel,
            }
        )

    if clean_os == "omnios":
        body = fetch(discovery)
        matches = sorted(
            set(re.findall(r"omnios-r([0-9]+)\.cloud\.qcow2", body)),
            key=int,
        )
        if not matches:
            raise ValueError("Unable to discover OmniOS stable cloud qcow2")
        release = f"r{matches[-1]}"
        artifact = _validate_safe_filename(f"omnios-{release}.cloud.qcow2")
        dir_url = "https://downloads.omnios.org/media/stable"
        return ImageSpec(
            **{
                **base_spec.to_dict(),
                "url": _validate_allowed_url(f"{dir_url}/{artifact}", clean_os),
                "checksum_url": _validate_allowed_url(f"{dir_url}/{artifact}.sha256", clean_os),
                "resolved_version": release,
            }
        )

    if clean_os == "almalinux":
        return apply_image_pin(
            _resolve_almalinux(base_spec, fetch(discovery), cpu_v3=cpu_v3, isa_variant=isa_variant),
            version=version,
            kernel=kernel,
        )

    policy = LATEST_RESOLUTION_POLICIES.get(clean_os)
    if policy is not None:
        return apply_image_pin(
            base_spec,
            version=version,
            kernel=kernel,
            isa_variant=isa_variant or policy.default_isa,
        )

    raise KeyError(f"Dynamic resolution is not implemented for OS: {clean_os}")


def load_image_catalog() -> dict[str, ImageSpec]:
    """Return the active image catalog, allowing optional JSON override via env."""
    catalog = dict(DEFAULT_IMAGE_CATALOG)
    override = os.environ.get("POLYCTF_IMAGE_CATALOG")
    if override and Path(override).is_file():
        data = json.loads(Path(override).read_text(encoding="utf-8"))
        for key, item in data.items():
            clean = normalize_os_id(key)
            catalog[clean] = ImageSpec(os_id=clean, **item)
    return catalog


def get_image_spec(os_id: str) -> ImageSpec:
    """Look up an ImageSpec by normalized os_id."""
    clean = normalize_os_id(os_id)
    catalog = load_image_catalog()
    if clean not in catalog:
        raise KeyError(f"Unsupported OS image: {clean}")
    return catalog[clean]


def hash_file(path: Path, algo: str = "sha512") -> str:
    """Compute a streaming cryptographic digest of a local file."""
    hasher = hashlib.new(algo)
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def parse_checksum_line(content: str, filename: str, algo: str = "sha512") -> str:
    """Extract a validated hex digest for filename from GNU, BSD, signify, or single-token files."""
    normalized_algo = algo.lower()
    if normalized_algo not in ("sha256", "sha512"):
        raise ValueError(f"Unsupported checksum algorithm: {algo}")
    expected_len = 128 if normalized_algo == "sha512" else 64
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    for line in lines:
        if line.startswith("#") or line.lower().startswith("untrusted comment:"):
            continue
        if line.upper().startswith(f"{normalized_algo.upper()} (") and ") =" in line:
            inside = line.split("(", 1)[1].split(")", 1)[0].strip()
            digest = line.split("=", 1)[1].strip().lower()
            if inside == filename and len(digest) == expected_len and HEX_RE.fullmatch(digest):
                return digest
        parts = line.split()
        if len(parts) >= 2 and parts[-1].lstrip("*") == filename:
            digest = parts[0].lower()
            if len(digest) == expected_len and HEX_RE.fullmatch(digest):
                return digest
        if len(parts) == 1:
            digest = parts[0].lower()
            if len(digest) == expected_len and HEX_RE.fullmatch(digest):
                return digest
    raise ValueError(f"Checksum for {filename!r} ({normalized_algo}) not found")



_DEST_LOCKS_GUARD = threading.Lock()
_DEST_LOCKS: dict[str, threading.Lock] = {}


def _dest_lock(dest: Path) -> threading.Lock:
    key = str(dest.resolve())
    with _DEST_LOCKS_GUARD:
        lock = _DEST_LOCKS.get(key)
        if lock is None:
            lock = threading.Lock()
            _DEST_LOCKS[key] = lock
        return lock

def download_verified_https(
    url: str,
    dest: Path,
    expected_hash: str,
    algo: str = "sha512",
    max_bytes: int = 2 * 1024**3,
    allowed_hosts: frozenset[str] | None = None,
) -> Path:
    """Download an HTTPS artifact with size cap, constant-time digest check, and atomic rename."""
    safe_url = validate_https_url(url, allowed_hosts=allowed_hosts)
    expected = validate_hex_digest(expected_hash, algo)
    dest.parent.mkdir(parents=True, exist_ok=True)
    opener = urllib.request.build_opener(_HttpsOnlyRedirectHandler(allowed_hosts))
    with _dest_lock(dest):
        if dest.is_file():
            try:
                existing_digest = hash_file(dest, algo).lower()
                if hmac.compare_digest(existing_digest, expected):
                    return dest
            except OSError:
                pass
        fd, tmp_name = tempfile.mkstemp(prefix=f".{dest.name}.", suffix=".part", dir=str(dest.parent))
        part = Path(tmp_name)
        hasher = hashlib.new(algo)
        total = 0
        try:
            with opener.open(safe_url, timeout=60) as resp, os.fdopen(fd, "wb") as out:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_bytes:
                        raise PolyCTFSecurityError(
                            f"Download exceeded size cap ({max_bytes} bytes) for {dest.name}"
                        )
                    hasher.update(chunk)
                    out.write(chunk)
            actual = hasher.hexdigest().lower()
            if not hmac.compare_digest(actual, expected):
                raise PolyCTFSecurityError(
                    f"Checksum mismatch for {dest.name}: got {actual[:16]}..."
                )
            os.replace(part, dest)
            return dest
        finally:
            if part.exists():
                part.unlink()


def decompress_xz(src: Path, dest: Path, max_bytes: int = 8 * 1024**3) -> Path:
    """Stream-decompress an .xz image into dest atomically with an output size limit."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    with _dest_lock(dest):
        if dest.is_file():
            try:
                existing_digest = hash_file(dest, algo).lower()
                if hmac.compare_digest(existing_digest, expected):
                    return dest
            except OSError:
                pass
        fd, tmp_name = tempfile.mkstemp(prefix=f".{dest.name}.", suffix=".part", dir=str(dest.parent))
        part = Path(tmp_name)
        total = 0
        try:
            with lzma.open(src, "rb") as inp, os.fdopen(fd, "wb") as out:
                while True:
                    chunk = inp.read(65536)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_bytes:
                        raise PolyCTFSecurityError(
                            f"Decompressed image exceeded size cap ({max_bytes} bytes)"
                        )
                    out.write(chunk)
            os.replace(part, dest)
            return dest
        finally:
            if part.exists():
                part.unlink()


def base_image_path(images_dir: Path, os_id: str) -> Path:
    """Return the canonical local path for an OS base qcow2 image."""
    spec = get_image_spec(os_id)
    return ensure_within(images_dir, Path(spec.filename))


def build_cow_overlay_cmd(
    base_image: Path, overlay_path: Path, size: str | None = None
) -> list[str]:
    """Construct the qemu-img Copy-on-Write backing command without executing it."""
    cmd = [
        "qemu-img",
        "create",
        "-f",
        "qcow2",
        "-F",
        "qcow2",
        "-b",
        str(base_image.resolve()),
        str(overlay_path),
    ]
    if size:
        cmd.append(size)
    return cmd


def create_cow_overlay(
    base_image: Path, overlay_path: Path, size: str | None = None
) -> Path:
    """Create a fast Copy-on-Write qcow2 delta overlay backed by an immutable base image."""
    if not base_image.is_file():
        raise FileNotFoundError(f"Base image not found: {base_image}")
    overlay_path.parent.mkdir(parents=True, exist_ok=True)
    if overlay_path.exists():
        overlay_path.unlink()
    cmd = build_cow_overlay_cmd(base_image, overlay_path, size=size)
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    return overlay_path


def _find_shell_cache_match(os_id: str) -> Path | None:
    """Optionally locate a matching pre-cached image in ~/.cache/vm-images."""
    patterns: dict[str, tuple[str, ...]] = {
        "alpine": ("alpine-*-x86_64-cloudinit-*.qcow2", "alpine-*.qcow2"),
        "debian": ("debian-*-generic-amd64.raw", "debian-*.qcow2"),
        "freebsd": ("FreeBSD-*-amd64-BASIC-CLOUDINIT-ufs.raw", "FreeBSD-*.raw"),
        "openbsd": ("openbsd-*.img", "openbsd-*.qcow2"),
        "netbsd": ("NetBSD-*-amd64-live.img", "NetBSD-*.img"),
        "omnios": ("omnios-*.cloud.raw", "omnios-*.qcow2"),
    }
    cache_dir = Path.home() / ".cache" / "vm-images"
    if not cache_dir.is_dir():
        return None
    for pat in patterns.get(os_id, ()):
        cands = sorted(cache_dir.glob(pat), key=lambda p: p.stat().st_mtime, reverse=True)
        for cand in cands:
            if cand.is_file() and cand.stat().st_size > 1024 * 1024:
                return cand
    return None


def _decompress_gz(src: Path, dest: Path, max_bytes: int = 8 * 1024**3) -> Path:
    """Stream-decompress a .gz image into dest atomically with an output size limit."""
    import gzip

    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{dest.name}.", suffix=".part", dir=str(dest.parent))
    part = Path(tmp_name)
    total = 0
    try:
        with gzip.open(src, "rb") as inp, os.fdopen(fd, "wb") as out:
            while True:
                chunk = inp.read(65536)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise PolyCTFSecurityError(
                        f"Decompressed image exceeded size cap ({max_bytes} bytes)"
                    )
                out.write(chunk)
        os.replace(part, dest)
        return dest
    finally:
        if part.exists():
            part.unlink()


def ensure_base_image(
    images_dir: Path,
    os_id: str,
    allow_shell_cache: bool = True,
) -> Path:
    """Ensure a verified local base qcow2 image exists, downloading if missing."""
    clean_os = normalize_os_id(os_id)
    target = base_image_path(images_dir, clean_os)
    if target.is_file() and target.stat().st_size > 1024 * 1024:
        return target
    images_dir.mkdir(parents=True, exist_ok=True)
    if allow_shell_cache:
        cached = _find_shell_cache_match(clean_os)
        if cached is not None:
            if cached.suffix.lower() == ".qcow2":
                shutil.copy2(cached, target)
            else:
                subprocess.run(
                    ["qemu-img", "convert", "-f", "raw", "-O", "qcow2", str(cached), str(target)],
                    check=True,
                    capture_output=True,
                    text=True,
                )
            return target
    spec = resolve_latest_image(clean_os)
    if not spec.url or not spec.checksum_url:
        raise FileNotFoundError(f"Base image not found and no download URL configured: {target}")
    os_hosts = ALLOWED_IMAGE_HOSTS.get(clean_os)
    opener = urllib.request.build_opener(_HttpsOnlyRedirectHandler(os_hosts))
    checksum_url = validate_https_url(spec.checksum_url, allowed_hosts=os_hosts)
    with opener.open(checksum_url, timeout=30) as resp:
        checksum_text = resp.read().decode("utf-8", errors="replace")
    artifact_name = Path(urlparse(spec.url).path).name
    expected_digest = parse_checksum_line(checksum_text, artifact_name, algo=spec.checksum_algo)
    download_dest = ensure_within(images_dir, Path(artifact_name))
    download_verified_https(
        spec.url,
        download_dest,
        expected_digest,
        algo=spec.checksum_algo,
        allowed_hosts=os_hosts,
    )
    unpacked = download_dest
    if spec.compressed_ext == ".xz" or download_dest.suffix.lower() == ".xz":
        unpacked = images_dir / download_dest.stem
        decompress_xz(download_dest, unpacked)
        download_dest.unlink(missing_ok=True)
    elif spec.compressed_ext == ".gz" or download_dest.suffix.lower() == ".gz":
        unpacked = images_dir / download_dest.stem
        _decompress_gz(download_dest, unpacked)
        download_dest.unlink(missing_ok=True)
    if unpacked.resolve() == target.resolve():
        return target
    if unpacked.suffix.lower() == ".qcow2":
        os.replace(unpacked, target)
    else:
        subprocess.run(
            ["qemu-img", "convert", "-f", "raw", "-O", "qcow2", str(unpacked), str(target)],
            check=True,
            capture_output=True,
            text=True,
        )
        unpacked.unlink(missing_ok=True)
    return target
