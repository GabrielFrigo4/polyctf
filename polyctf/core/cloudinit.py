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


def find_host_ssh_pubkeys() -> list[str]:
    """Return existing host SSH public key lines without touching private keys."""
    ssh_dir = Path.home() / ".ssh"
    keys: list[str] = []
    for name in ("id_ed25519.pub", "id_ecdsa.pub", "id_rsa.pub"):
        path = ssh_dir / name
        if not path.is_file():
            continue
        try:
            for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = raw.strip()
                if line.startswith(("ssh-", "ecdsa-")) and line not in keys:
                    keys.append(line)
        except OSError:
            continue
    return keys


def build_ssh_bootstrap_script(
    ssh_authorized_keys: list[str] | None = None,
    default_user: str = "",
) -> str:
    """Return a POSIX sh snippet that installs keys and starts sshd offline."""
    parts = [
        "if command -v ip >/dev/null 2>&1 && ! ip -4 addr show scope global 2>/dev/null | grep -q 'inet '; then "
        "_ni=$(ip -o link show 2>/dev/null | awk -F': ' '$2 != \"lo\" { sub(/@.*/, \"\", $2); print $2; exit }'); "
        "if [ -n \"$_ni\" ]; then "
        "ip link set \"$_ni\" up 2>/dev/null || true; "
        "(command -v udhcpc >/dev/null 2>&1 && udhcpc -i \"$_ni\" -n -q >/dev/null 2>&1) || true; "
        "(command -v dhclient >/dev/null 2>&1 && dhclient -1 \"$_ni\" >/dev/null 2>&1) || true; "
        "fi; fi",
        "if [ -d /etc/ssh ]; then "
        "mkdir -p /etc/ssh/sshd_config.d && "
        "printf 'UseDNS no\\nGSSAPIAuthentication no\\n' > /etc/ssh/sshd_config.d/99-polyctf.conf; "
        "fi",
        "if command -v ssh-keygen >/dev/null 2>&1; then ssh-keygen -A >/dev/null 2>&1 || true; fi",
    ]
    keys = [k.strip() for k in (ssh_authorized_keys or []) if k and k.strip()]
    clean_user = default_user.strip()
    if keys and clean_user:
        q_user = shlex.quote(clean_user)
        key_cmds = [
            f"grep -qxF {shlex.quote(k)} \"$ak\" 2>/dev/null || printf '%s\\n' {shlex.quote(k)} >> \"$ak\""
            for k in keys
        ]
        parts.append(
            f"sed -i -e 's/^{clean_user}:!/{clean_user}:*/' -e 's/^root:!/root:*/' /etc/shadow 2>/dev/null || true"
        )
        parts.append(
            f"if id {q_user} >/dev/null 2>&1; then "
            f"hd=$(eval echo ~{q_user} 2>/dev/null || echo /home/{q_user}); "
            "mkdir -p \"$hd/.ssh\" && chmod 0700 \"$hd/.ssh\" && "
            "ak=\"$hd/.ssh/authorized_keys\" && touch \"$ak\" && "
            + " && ".join(key_cmds)
            + f" && chmod 0600 \"$ak\" && chown -R {q_user}:{q_user} \"$hd/.ssh\" 2>/dev/null || chown -R {q_user} \"$hd/.ssh\" 2>/dev/null || true; "
            "fi"
        )
    parts.append(
        "if command -v rc-update >/dev/null 2>&1 && [ -x /etc/init.d/sshd ]; then "
        "rc-update add sshd default >/dev/null 2>&1 || true; "
        "fi"
    )
    parts.append(
        "if command -v rc-service >/dev/null 2>&1 && [ -x /etc/init.d/sshd ]; then "
        "rc-service sshd restart >/dev/null 2>&1 || rc-service sshd start >/dev/null 2>&1 || true; "
        "elif command -v systemctl >/dev/null 2>&1; then "
        "systemctl restart ssh >/dev/null 2>&1 || systemctl start ssh >/dev/null 2>&1 || "
        "systemctl restart sshd >/dev/null 2>&1 || systemctl start sshd >/dev/null 2>&1 || true; "
        "fi"
    )
    return "; ".join(parts)


def _validate_arena_ip(arena_ip: str) -> str:
    """Validate that an arena IP is a private RFC 1918 IPv4 address or CIDR."""
    try:
        iface = ipaddress.IPv4Interface(arena_ip if "/" in arena_ip else f"{arena_ip}/24")
    except ValueError as exc:
        raise PolyCTFSecurityError(f"Invalid arena IP {arena_ip!r}") from exc
    if not iface.ip.is_private or iface.ip.is_loopback or iface.ip.is_link_local:
        raise PolyCTFSecurityError(f"Arena IP must be private RFC 1918: {arena_ip!r}")
    return f"{iface.ip}/{iface.network.prefixlen}"


def _yaml_dq(val: str) -> str:
    return '"' + val.replace("\\", "\\\\").replace('"', '\\"') + '"'


def render_seed_files(
    instance_id: str,
    hostname: str,
    flag_dir: str,
    flag_files: dict[str, str],
    provision_script: str = "",
    arena_ip: str | None = None,
    ssh_authorized_keys: list[str] | None = None,
    default_user: str = "",
) -> dict[str, bytes]:
    """Render NoCloud meta-data, user-data, and network-config payloads."""
    meta = f"instance-id: {instance_id}\nlocal-hostname: {hostname}\n"
    clean_keys = [k.strip() for k in (ssh_authorized_keys or []) if k and k.strip()]
    clean_user = default_user.strip()
    lines = ["#cloud-config", f"hostname: {hostname}", "disable_root: false", "package_update: false", "package_upgrade: false"]
    if clean_keys:
        lines.append("ssh_authorized_keys:")
        for key in clean_keys:
            lines.append(f"  - {key}")
    if clean_keys and clean_user:
        lines.extend(
            [
                "users:",
                f"  - name: {clean_user}",
                *(["    groups: wheel", "    shell: /bin/sh"] if clean_user == "alpine" else []),
                "    lock_passwd: false",
                "    passwd: '*'",
                "    ssh_authorized_keys:",
            ]
        )
        for key in clean_keys:
            lines.append(f"      - {key}")
    lines.append("write_files:")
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
    runcmd: list[str] = []
    ssh_boot = build_ssh_bootstrap_script(clean_keys, default_user=clean_user)
    runcmd.append(f"  - {_yaml_dq(ssh_boot)}")
    if provision_script.strip():
        encoded_script = base64.b64encode(provision_script.encode("utf-8")).decode("ascii")
        lines.extend(
            [
                "  - path: /opt/polyctf/setup.sh",
                "    encoding: b64",
                "    permissions: '0700'",
                f"    content: {encoded_script}",
            ]
        )
        runcmd.append("  - /bin/sh /opt/polyctf/setup.sh")
    lines.append("runcmd:")
    lines.extend(runcmd)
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


def _rock_ridge_px(mode: int, nlink: int = 1) -> bytes:
    return b"PX\x2c\x01" + _both_endian_32(mode) + _both_endian_32(nlink) + _both_endian_32(0) + _both_endian_32(0) + _both_endian_32(0)


def _rock_ridge_nm(filename: str) -> bytes:
    raw = filename.encode("utf-8")
    return b"NM" + struct.pack("<BBB", 5 + len(raw), 1, 0) + raw


def _rock_ridge_er() -> bytes:
    ident = b"RRIP_1991A"
    des = b"THE ROCK RIDGE INTERCHANGE PROTOCOL PROVIDES SUPPORT FOR POSIX FILE SYSTEM SEMANTICS"
    src = b"PLEASE CONTACT DISC PUBLISHER FOR SPECIFICATION SOURCE."
    er_len = 8 + len(ident) + len(des) + len(src)
    return bytes([ord("E"), ord("R"), er_len, 1, len(ident), len(des), len(src), 1]) + ident + des + src


def _susp_ce(lba: int, length: int) -> bytes:
    return b"CE\x1c\x01" + _both_endian_32(lba) + _both_endian_32(0) + _both_endian_32(length)


def write_iso9660_pure(files: dict[str, bytes], out_path: Path, label: str = "cidata") -> Path:
    """Write a minimal ECMA-119 ISO9660 image with Rock Ridge SP/PX/NM entries in pure Python."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    vol_id = label.upper().encode("ascii", errors="ignore")[:32].ljust(32, b" ")
    ordered = sorted(files.items())
    root_lba = 20
    ce_lba = 21
    er_entry = _rock_ridge_er()
    next_lba = 22
    file_extents: list[tuple[str, bytes, int]] = []
    for fname, payload in ordered:
        sectors = max(1, (len(payload) + SECTOR_SIZE - 1) // SECTOR_SIZE)
        file_extents.append((fname, payload, next_lba))
        next_lba += sectors
    total_sectors = max(next_lba, 300)

    root_entries = bytearray()
    sp = b"SP\x07\x01\xbe\xef\x00"
    root_px = _rock_ridge_px(0o040755, 2)
    root_ce = _susp_ce(ce_lba, len(er_entry))
    root_entries.extend(_dir_record(b"\x00", root_lba, SECTOR_SIZE, 0x02, susp=sp + root_px + root_ce))
    root_entries.extend(_dir_record(b"\x01", root_lba, SECTOR_SIZE, 0x02, susp=root_px))
    for idx, (fname, payload, lba) in enumerate(file_extents, start=1):
        iso_name = f"F{idx:04d}.DAT;1".encode("ascii")
        root_entries.extend(_dir_record(iso_name, lba, len(payload), 0x00, susp=_rock_ridge_px(0o100644, 1) + _rock_ridge_nm(fname)))
    root_sector = bytes(root_entries).ljust(SECTOR_SIZE, b"\x00")
    ce_sector = er_entry.ljust(SECTOR_SIZE, b"\x00")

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
        fp.write(ce_sector)
        for _, payload, _ in file_extents:
            pad_len = (-len(payload)) % SECTOR_SIZE
            fp.write(payload)
            if len(payload) == 0:
                fp.write(b"\x00" * SECTOR_SIZE)
            elif pad_len:
                fp.write(b"\x00" * pad_len)
        if next_lba < total_sectors:
            fp.write(b"\x00" * ((total_sectors - next_lba) * SECTOR_SIZE))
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
