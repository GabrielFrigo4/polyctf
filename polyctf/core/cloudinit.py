"""NoCloud seed ISO generator with external tool probe and pure-Python ISO9660 fallback."""

from __future__ import annotations

import base64
import ipaddress
import shlex
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

from polyctf.core.security import PolyCTFSecurityError

SECTOR_SIZE = 2048


def _validate_arena_ip(arena_ip: str) -> str:
    """Validate that an arena IP is a private RFC 1918 IPv4 address or CIDR."""
    try:
        iface = ipaddress.IPv4Interface(arena_ip if "/" in arena_ip else f"{arena_ip}/24")
    except ValueError as exc:
        raise PolyCTFSecurityError(f"Invalid arena IP {arena_ip!r}") from exc
    if not iface.ip.is_private or iface.ip.is_loopback or iface.ip.is_link_local:
        raise PolyCTFSecurityError(f"Arena IP must be private RFC 1918: {arena_ip!r}")
    return f"{iface.ip}/{iface.network.prefixlen}"


def render_seed_files(
    instance_id: str,
    hostname: str,
    flag_dir: str,
    flag_files: dict[str, str],
    provision_script: str = "",
    arena_ip: str | None = None,
) -> dict[str, bytes]:
    """Render NoCloud meta-data, user-data, and network-config payloads."""
    meta = f"instance-id: {instance_id}\nlocal-hostname: {hostname}\n"
    lines = ["#cloud-config", "write_files:"]
    for fname, flag_val in sorted(flag_files.items()):
        encoded = base64.b64encode((flag_val.strip() + "\n").encode("utf-8")).decode("ascii")
        lines.extend(
            [
                f"  - path: {flag_dir.rstrip('/')}/{fname}",
                "    encoding: b64",
                "    permissions: '0640'",
                f"    content: {encoded}",
            ]
        )
    if provision_script.strip():
        encoded_script = base64.b64encode(provision_script.encode("utf-8")).decode("ascii")
        lines.extend(
            [
                "  - path: /opt/polyctf/setup.sh",
                "    encoding: b64",
                "    permissions: '0700'",
                f"    content: {encoded_script}",
                "runcmd:",
                "  - ['/bin/sh', '/opt/polyctf/setup.sh']",
            ]
        )
    user_data = "\n".join(lines) + "\n"
    if arena_ip:
        cidr = _validate_arena_ip(arena_ip)
        net_cfg = (
            "version: 2\n"
            "ethernets:\n"
            "  default:\n"
            "    match:\n"
            "      name: 'e*'\n"
            "    dhcp4: true\n"
            "  arena_eth1:\n"
            "    match:\n"
            "      name: 'eth1'\n"
            "    dhcp4: false\n"
            f"    addresses: ['{cidr}']\n"
            "  arena_ens4:\n"
            "    match:\n"
            "      name: 'ens4'\n"
            "    dhcp4: false\n"
            f"    addresses: ['{cidr}']\n"
        )
    else:
        net_cfg = "version: 2\nethernets:\n  default:\n    match:\n      name: 'e*'\n    dhcp4: true\n"
    return {
        "meta-data": meta.encode("utf-8"),
        "user-data": user_data.encode("utf-8"),
        "network-config": net_cfg.encode("utf-8"),
    }


def render_serial_bootstrap(
    flag_dir: str,
    flag_files: dict[str, str],
    os_id: str = "openbsd",
    arena_ip: str | None = None,
) -> str:
    """Render a POSIX sh bootstrap snippet for serial-bootstrapped guests (OpenBSD/NetBSD)."""
    target_os = os_id.strip().lower()
    if target_os not in ("openbsd", "netbsd"):
        raise PolyCTFSecurityError(f"Unsupported serial bootstrap OS: {os_id!r}")
    cmds = [f"mkdir -p {shlex.quote(flag_dir)}"]
    for fname, flag_val in sorted(flag_files.items()):
        target = f"{flag_dir.rstrip('/')}/{fname}"
        cmds.append(f"printf '%s\\n' {shlex.quote(flag_val)} > {shlex.quote(target)}")
        cmds.append(f"chmod 0640 {shlex.quote(target)}")
    if arena_ip:
        cidr = _validate_arena_ip(arena_ip)
        ip_only, prefix = cidr.split("/", 1)
        iface = "vio1" if target_os == "openbsd" else "vioif1"
        if target_os == "openbsd":
            cmds.append(
                f"printf 'inet %s/%s NONE\\n' {shlex.quote(ip_only)} {shlex.quote(prefix)} > /etc/hostname.{iface}"
            )
            cmds.append(f"ifconfig {iface} inet {shlex.quote(cidr)} up")
        else:
            cmds.append(
                f"printf 'inet %s/%s up\\n' {shlex.quote(ip_only)} {shlex.quote(prefix)} > /etc/ifconfig.{iface}"
            )
            cmds.append(f"ifconfig {iface} inet {shlex.quote(cidr)} up")
    return " && ".join(cmds)


def _both_endian_16(val: int) -> bytes:
    return struct.pack("<H", val) + struct.pack(">H", val)


def _both_endian_32(val: int) -> bytes:
    return struct.pack("<I", val) + struct.pack(">I", val)


def _dir_record(name: bytes, extent_lba: int, data_len: int, flags: int, susp: bytes = b"") -> bytes:
    pad = b"\x00" if (len(name) % 2 == 0) else b""
    body = (
        struct.pack("<B", 0)
        + _both_endian_32(extent_lba)
        + _both_endian_32(data_len)
        + bytes([126, 12, 20, 0, 0, 0, 0])
        + struct.pack("<BBB", flags, 0, 0)
        + _both_endian_16(1)
        + struct.pack("<B", len(name))
        + name
        + pad
        + susp
    )
    if (len(body) + 1) % 2 == 1:
        body += b"\x00"
    return struct.pack("<B", len(body) + 1) + body


def _rock_ridge_nm(filename: str) -> bytes:
    raw = filename.encode("utf-8")
    return b"NM" + struct.pack("<BBB", 5 + len(raw), 1, 0) + raw


def write_iso9660_pure(files: dict[str, bytes], out_path: Path, label: str = "cidata") -> Path:
    """Write a minimal ECMA-119 ISO9660 image with Rock Ridge NM entries in pure Python."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    vol_id = label.upper().encode("ascii", errors="ignore")[:32].ljust(32, b" ")
    ordered = sorted(files.items())
    root_lba = 20
    next_lba = 21
    file_extents: list[tuple[str, bytes, int]] = []
    for fname, payload in ordered:
        sectors = max(1, (len(payload) + SECTOR_SIZE - 1) // SECTOR_SIZE)
        file_extents.append((fname, payload, next_lba))
        next_lba += sectors
    total_sectors = next_lba

    root_entries = bytearray()
    root_entries.extend(_dir_record(b"\x00", root_lba, SECTOR_SIZE, 0x02))
    root_entries.extend(_dir_record(b"\x01", root_lba, SECTOR_SIZE, 0x02))
    for idx, (fname, payload, lba) in enumerate(file_extents, start=1):
        iso_name = f"F{idx:04d}.DAT;1".encode("ascii")
        root_entries.extend(_dir_record(iso_name, lba, len(payload), 0x00, susp=_rock_ridge_nm(fname)))
    root_sector = bytes(root_entries).ljust(SECTOR_SIZE, b"\x00")

    pvd = bytearray(SECTOR_SIZE)
    pvd[0:7] = b"\x01CD001\x01"
    pvd[8:40] = b"LINUX".ljust(32, b" ")
    pvd[40:72] = vol_id
    pvd[80:88] = _both_endian_32(total_sectors)
    pvd[120:124] = _both_endian_16(1)
    pvd[124:128] = _both_endian_16(1)
    pvd[128:132] = _both_endian_16(SECTOR_SIZE)
    pvd[132:140] = _both_endian_32(10)
    pvd[140:144] = struct.pack("<I", 18)
    pvd[148:152] = struct.pack(">I", 19)
    pvd[156:190] = _dir_record(b"\x00", root_lba, SECTOR_SIZE, 0x02)
    pvd[881] = 1

    term = bytearray(SECTOR_SIZE)
    term[0:7] = b"\xffCD001\x01"
    path_l = (struct.pack("<BBIH", 1, 0, root_lba, 1) + b"\x00\x00").ljust(SECTOR_SIZE, b"\x00")
    path_m = (struct.pack(">BBIH", 1, 0, root_lba, 1) + b"\x00\x00").ljust(SECTOR_SIZE, b"\x00")

    with out_path.open("wb") as fp:
        fp.write(b"\x00" * (16 * SECTOR_SIZE))
        fp.write(pvd)
        fp.write(term)
        fp.write(path_l)
        fp.write(path_m)
        fp.write(root_sector)
        for _, payload, _ in file_extents:
            pad_len = (-len(payload)) % SECTOR_SIZE
            fp.write(payload)
            if len(payload) == 0:
                fp.write(b"\x00" * SECTOR_SIZE)
            elif pad_len:
                fp.write(b"\x00" * pad_len)
    return out_path


def detect_iso_tool() -> str | None:
    """Return the first available external ISO mastering tool, or None."""
    for tool in ("xorriso", "genisoimage", "mkisofs"):
        if shutil.which(tool):
            return tool
    return None


def build_seed_iso(files: dict[str, bytes], out_path: Path, label: str = "cidata") -> tuple[Path, str]:
    """Build a NoCloud seed ISO using an external tool or pure-Python ISO9660 fallback."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tool = detect_iso_tool()
    if tool is None:
        return (write_iso9660_pure(files, out_path, label=label), "python-iso9660")
    with tempfile.TemporaryDirectory(prefix="polyctf-seed-") as tmp:
        stage = Path(tmp)
        for name, content in files.items():
            (stage / name).write_bytes(content)
        if tool == "xorriso":
            cmd = [tool, "-as", "mkisofs", "-output", str(out_path), "-volid", label, "-joliet", "-rock", str(stage)]
        elif tool == "genisoimage":
            cmd = [tool, "-output", str(out_path), "-volid", label, "-joliet", "-rock", str(stage)]
        else:
            cmd = [tool, "-o", str(out_path), "-V", label, "-J", "-r", str(stage)]
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        return (out_path, tool)
