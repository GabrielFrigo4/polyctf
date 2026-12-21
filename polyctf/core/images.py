"""Base image catalog, verified HTTPS download, and CoW qcow2 overlay manager."""

from __future__ import annotations

import hashlib
import json
import lzma
import os
import shutil
import subprocess
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from polyctf.core.security import PolyCTFSecurityError, ensure_within, validate_https_url, validate_identifier


@dataclass(frozen=True)
class ImageSpec:
    """Metadata describing an official minimal base image for a guest OS."""

    os_id: str
    display_name: str
    url: str
    checksum_url: str
    checksum_algo: str
    filename: str
    compressed_ext: str
    uefi_required: bool
    cloudinit_impl: str
    default_user: str
    hardcore: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Serialize ImageSpec to a JSON-compatible dictionary."""
        return asdict(self)


DEFAULT_IMAGE_CATALOG: dict[str, ImageSpec] = {
    "debian64": ImageSpec(
        os_id="debian64",
        display_name="Debian 64 (genericcloud)",
        url="https://cloud.debian.org/images/cloud/trixie/latest/debian-13-genericcloud-amd64.qcow2",
        checksum_url="https://cloud.debian.org/images/cloud/trixie/latest/SHA512SUMS",
        checksum_algo="sha512",
        filename="debian64-base.qcow2",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="cloud-init",
        default_user="debian",
    ),
    "freebsd": ImageSpec(
        os_id="freebsd",
        display_name="FreeBSD (BASIC-CLOUDINIT)",
        url="https://download.freebsd.org/releases/VM-IMAGES/15.2-RELEASE/amd64/Latest/FreeBSD-15.2-RELEASE-amd64-BASIC-CLOUDINIT-ufs.qcow2.xz",
        checksum_url="https://download.freebsd.org/releases/VM-IMAGES/15.2-RELEASE/amd64/Latest/CHECKSUM.SHA512",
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
        url="https://cdn.openbsd.org/pub/OpenBSD/8.0/amd64/install80.img",
        checksum_url="https://cdn.openbsd.org/pub/OpenBSD/8.0/amd64/SHA256.sig",
        checksum_algo="sha256",
        filename="openbsd-base.qcow2",
        compressed_ext="",
        uefi_required=False,
        cloudinit_impl="serial-bootstrap",
        default_user="root",
        hardcore=True,
    ),
}


class _HttpsOnlyRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Block HTTP protocol downgrades during HTTPS image downloads."""

    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> Any:
        validate_https_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def load_image_catalog() -> dict[str, ImageSpec]:
    """Return the active image catalog, allowing optional JSON override via env."""
    catalog = dict(DEFAULT_IMAGE_CATALOG)
    override = os.environ.get("POLYCTF_IMAGE_CATALOG")
    if override and Path(override).is_file():
        data = json.loads(Path(override).read_text(encoding="utf-8"))
        for key, item in data.items():
            clean = validate_identifier(key, "os_id")
            catalog[clean] = ImageSpec(os_id=clean, **item)
    return catalog


def get_image_spec(os_id: str) -> ImageSpec:
    """Look up an ImageSpec by validated os_id."""
    clean = validate_identifier(os_id, "os_id")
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


def parse_checksum_line(manifest_text: str, target_filename: str, algo: str = "sha512") -> str | None:
    """Extract the expected hex digest for target_filename from GNU or BSD checksum files."""
    expected_len = 128 if algo == "sha512" else 64
    for line in manifest_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.upper().startswith(f"{algo.upper()} (") and ") =" in stripped:
            inside = stripped.split("(", 1)[1].split(")", 1)[0]
            digest = stripped.split("=", 1)[1].strip().lower()
            if inside == target_filename and len(digest) == expected_len:
                return digest
        parts = stripped.split()
        if len(parts) >= 2 and parts[-1].lstrip("*") == target_filename:
            digest = parts[0].lower()
            if len(digest) == expected_len:
                return digest
    return None


def download_verified_https(url: str, dest: Path, expected_hash: str, algo: str = "sha512") -> Path:
    """Download an HTTPS artifact to a .part file, verify digest, and atomically rename."""
    safe_url = validate_https_url(url)
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    opener = urllib.request.build_opener(_HttpsOnlyRedirectHandler)
    hasher = hashlib.new(algo)
    try:
        with opener.open(safe_url, timeout=60) as resp, part.open("wb") as out:
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                hasher.update(chunk)
                out.write(chunk)
        actual = hasher.hexdigest().lower()
        if actual != expected_hash.lower():
            raise PolyCTFSecurityError(f"Checksum mismatch for {dest.name}: got {actual[:16]}...")
        os.replace(part, dest)
        return dest
    finally:
        if part.exists():
            part.unlink()


def decompress_xz(src: Path, dest: Path) -> Path:
    """Stream-decompress an .xz image into dest atomically."""
    part = dest.with_suffix(dest.suffix + ".part")
    try:
        with lzma.open(src, "rb") as inp, part.open("wb") as out:
            shutil.copyfileobj(inp, out, length=65536)
        os.replace(part, dest)
        return dest
    finally:
        if part.exists():
            part.unlink()


def base_image_path(images_dir: Path, os_id: str) -> Path:
    """Return the canonical local path for an OS base qcow2 image."""
    spec = get_image_spec(os_id)
    return ensure_within(images_dir, Path(spec.filename))


def build_cow_overlay_cmd(base_image: Path, overlay_path: Path, size: str | None = None) -> list[str]:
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


def create_cow_overlay(base_image: Path, overlay_path: Path, size: str | None = None) -> Path:
    """Create a fast Copy-on-Write qcow2 delta overlay backed by an immutable base image."""
    if not base_image.is_file():
        raise FileNotFoundError(f"Base image not found: {base_image}")
    overlay_path.parent.mkdir(parents=True, exist_ok=True)
    if overlay_path.exists():
        overlay_path.unlink()
    cmd = build_cow_overlay_cmd(base_image, overlay_path, size=size)
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    return overlay_path
