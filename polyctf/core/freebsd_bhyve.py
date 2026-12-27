"""Real FreeBSD bhyve VM lifecycle helper with raw disk conversion, tap networking, and logs."""

from __future__ import annotations

import base64
import ipaddress
import json
import os
import re
import shlex
import shutil
import socket
import subprocess
import time
from pathlib import Path
from typing import Any

from polyctf.core.cloudinit import build_seed_iso
from polyctf.core.security import PolyCTFSecurityError, validate_identifier

DEFAULT_BRIDGE = "vm-public"
DEFAULT_GATEWAY = "192.168.8.1"
DEFAULT_NET_PREFIX = "192.168.8."
DEFAULT_UEFI_FIRMWARE = Path("/usr/local/share/uefi-firmware/BHYVE_UEFI.fd")
STATIC_IP_RANGE = range(50, 240)

SHELL_CACHE_PATTERNS: dict[str, tuple[str, ...]] = {
    "alpine": ("alpine-*-x86_64-cloudinit-*.qcow2", "alpine-*.qcow2"),
    "debian": ("debian-*-generic-amd64.raw", "debian-*.qcow2"),
    "freebsd": ("FreeBSD-*-amd64-BASIC-CLOUDINIT-ufs.raw", "FreeBSD-*.raw"),
    "openbsd": ("openbsd-*.img", "openbsd-*.qcow2"),
    "netbsd": ("NetBSD-*-amd64-live.img", "NetBSD-*.img"),
    "omnios": ("omnios-*.cloud.raw", "omnios-*.qcow2"),
}


def detect_priv_prefix() -> list[str]:
    """Return non-interactive privilege escalation prefix on FreeBSD hosts."""
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        return []
    for tool in ("sudo", "doas"):
        if shutil.which(tool):
            try:
                res = subprocess.run(
                    [tool, "-n", "true"],
                    check=False,
                    capture_output=True,
                    timeout=5,
                )
                if res.returncode == 0:
                    return [tool, "-n"]
            except (OSError, subprocess.SubprocessError):
                continue
    raise PolyCTFSecurityError(
        "Sem elevação não-interativa disponível (sudo -n / doas -n) para operar bhyve/jail no FreeBSD."
    )


def find_tail(log_path: Path, max_lines: int = 20) -> str:
    """Return the trailing lines of a log file for honest error reporting."""
    if not log_path.is_file():
        return ""
    try:
        lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
        return "\n".join(lines[-max_lines:])
    except OSError:
        return ""


def find_shell_cached_image(os_id: str) -> Path | None:
    """Optionally locate a matching pre-cached image in ~/.cache/vm-images."""
    cache_dir = Path.home() / ".cache" / "vm-images"
    if not cache_dir.is_dir():
        return None
    for pat in SHELL_CACHE_PATTERNS.get(os_id, ()):
        matches = sorted(cache_dir.glob(pat), key=lambda p: p.stat().st_mtime, reverse=True)
        for cand in matches:
            if cand.is_file() and cand.stat().st_size > 1024 * 1024:
                return cand
    return None


def convert_to_raw(src_image: Path, dest_raw: Path, min_size_gb: int = 0) -> Path:
    """Convert any supported disk image (qcow2/raw) to a raw file for bhyve."""
    if not src_image.is_file():
        raise FileNotFoundError(f"Imagem base não encontrada: {src_image}")
    dest_raw.parent.mkdir(parents=True, exist_ok=True)
    if dest_raw.exists():
        dest_raw.unlink()
    fmt = "qcow2" if src_image.suffix.lower() == ".qcow2" else "raw"
    if fmt == "raw":
        shutil.copy2(src_image, dest_raw)
    else:
        subprocess.run(
            ["qemu-img", "convert", "-f", "qcow2", "-O", "raw", str(src_image), str(dest_raw)],
            check=True,
            capture_output=True,
            text=True,
        )
    if min_size_gb > 0:
        target_bytes = min_size_gb * 1024 * 1024 * 1024
        if dest_raw.stat().st_size < target_bytes:
            with dest_raw.open("r+b") as fp:
                fp.truncate(target_bytes)
    return dest_raw


def detect_bridge_and_gateway(priv: list[str]) -> tuple[str, str]:
    """Locate an active FreeBSD bridge interface and its IPv4 gateway."""
    try:
        res = subprocess.run(
            ["ifconfig", DEFAULT_BRIDGE],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
        if res.returncode == 0:
            match = re.search(r"\binet\s+(\d+\.\d+\.\d+\.\d+)", res.stdout)
            if match:
                return (DEFAULT_BRIDGE, match.group(1))
    except (OSError, subprocess.SubprocessError):
        pass
    # Fall back to scanning any bridge interface with an inet address.
    try:
        res = subprocess.run(["ifconfig", "-l"], check=False, capture_output=True, text=True, timeout=5)
        for iface in res.stdout.split():
            if not (iface.startswith("bridge") or iface.startswith("vm-")):
                continue
            info = subprocess.run(["ifconfig", iface], check=False, capture_output=True, text=True, timeout=5)
            match = re.search(r"\binet\s+(\d+\.\d+\.\d+\.\d+)", info.stdout)
            if match:
                return (iface, match.group(1))
    except (OSError, subprocess.SubprocessError):
        pass
    raise PolyCTFSecurityError(
        "Nenhuma bridge IPv4 ativa encontrada no FreeBSD (esperado vm-public ou bridge0)."
    )


def allocate_bridge_ip(
    gateway_ip: str,
    used_ips: set[str] | None = None,
    start_octet: int = 50,
) -> str:
    """Select an unused RFC 1918 IPv4 address on the bridge /24 subnet."""
    net = ipaddress.IPv4Network(f"{gateway_ip}/24", strict=False)
    base = ".".join(str(net.network_address).split(".")[:3]) + "."
    used = used_ips or set()
    for octet in range(max(10, start_octet), 240):
        cand = f"{base}{octet}"
        if cand == gateway_ip or cand in used:
            continue
        return cand
    raise PolyCTFSecurityError(f"Sem IPs livres disponíveis na sub-rede {net}.")


def create_tap_on_bridge(priv: list[str], bridge: str) -> str:
    """Create a FreeBSD tap interface, mark it up, and attach it to the bridge."""
    res = subprocess.run(
        [*priv, "ifconfig", "tap", "create"],
        check=True,
        capture_output=True,
        text=True,
        timeout=10,
    )
    tap_name = res.stdout.strip().splitlines()[-1].strip()
    if not re.fullmatch(r"tap[0-9]+", tap_name):
        raise PolyCTFSecurityError(f"Nome de tap inesperado: {tap_name!r}")
    subprocess.run([*priv, "ifconfig", tap_name, "up"], check=True, capture_output=True, text=True, timeout=10)
    subprocess.run(
        [*priv, "ifconfig", bridge, "addm", tap_name],
        check=True,
        capture_output=True,
        text=True,
        timeout=10,
    )
    return tap_name


def destroy_tap(priv: list[str], tap_name: str) -> None:
    """Detach and destroy a FreeBSD tap interface best-effort."""
    if not tap_name or not re.fullmatch(r"tap[0-9]+", tap_name):
        return
    subprocess.run([*priv, "ifconfig", tap_name, "destroy"], check=False, capture_output=True, text=True, timeout=10)


def ensure_ssh_keypair(key_dir: Path) -> tuple[Path, str]:
    """Ensure an Ed25519 SSH keypair exists in key_dir and return (priv_path, pubkey)."""
    key_dir.mkdir(parents=True, exist_ok=True)
    priv_key = key_dir / "id_ed25519"
    pub_key = key_dir / "id_ed25519.pub"
    if not priv_key.is_file() or not pub_key.is_file():
        if priv_key.exists():
            priv_key.unlink()
        if pub_key.exists():
            pub_key.unlink()
        subprocess.run(
            ["ssh-keygen", "-t", "ed25519", "-N", "", "-C", "polyctf-e2e", "-f", str(priv_key)],
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
        )
        os.chmod(priv_key, 0o600)
    return priv_key, pub_key.read_text(encoding="utf-8").strip()


def format_ssh_command(user: str, host: str, port: int = 22, key_path: Path | None = None) -> str:
    """Build a frictionless, non-interactive SSH command without X11 forwarding."""
    parts = [
        "ssh",
        "-o",
        "StrictHostKeyChecking=no",
        "-o",
        "UserKnownHostsFile=/dev/null",
    ]
    if key_path is not None:
        parts.extend(["-i", str(key_path)])
    if port != 22:
        parts.extend(["-p", str(int(port))])
    parts.append(f"{user}@{host}")
    return " ".join(parts)


def build_bhyve_seed_iso(
    dest_iso: Path,
    vm_name: str,
    os_id: str,
    user: str,
    pubkey: str,
    guest_ip: str,
    gateway_ip: str,
    flag_dir: str = "",
    flag_files: dict[str, str] | None = None,
    service_script: str = "",
    target_ip: str = "",
    attackbox_profile: bool = False,
) -> tuple[Path, str]:
    """Build a NoCloud ISO configuring SSH, static IP, flags, service, and optional attackbox-shell."""
    q_user = shlex.quote(user)
    groups = "wheel" if os_id in ("alpine", "freebsd") else "sudo"
    shell_bin = "/bin/bash" if os_id == "debian" else "/bin/sh"
    lines = [
        "#cloud-config",
        f"hostname: {vm_name}",
        "disable_root: false",
        "users:",
        f"  - name: {user}",
        f"    groups: {groups}",
        f"    shell: {shell_bin}",
        "    lock_passwd: false",
        "    passwd: '*'",
        "    ssh_authorized_keys:",
        f"      - {pubkey}",
        "ssh_pwauth: false",
        "write_files:",
    ]
    if flag_dir and flag_files:
        for fname, fval in sorted(flag_files.items()):
            b64 = base64.b64encode((fval.strip() + "\n").encode("utf-8")).decode("ascii")
            lines.extend(
                [
                    f"  - path: {flag_dir.rstrip('/')}/{fname}",
                    "    encoding: b64",
                    "    permissions: '0644'",
                    f"    content: {b64}",
                ]
            )
    if service_script.strip():
        guest_srv = service_script.replace('("127.0.0.1", port)', '("0.0.0.0", port)')
        b64_srv = base64.b64encode(guest_srv.encode("utf-8")).decode("ascii")
        lines.extend(
            [
                "  - path: /opt/polyctf/app/server.py",
                "    encoding: b64",
                "    permissions: '0755'",
                f"    content: {b64_srv}",
            ]
        )
    runcmd: list[str] = []
    if os_id == "freebsd":
        runcmd.append(
            f"sysrc hostname={shlex.quote(vm_name)} ifconfig_vtnet0=\"inet {guest_ip} netmask 255.255.255.0\" defaultrouter=\"{gateway_ip}\" sshd_enable=YES >/dev/null 2>&1 || true; ifconfig vtnet0 inet {guest_ip} netmask 255.255.255.0 up 2>/dev/null || true; route delete default >/dev/null 2>&1 || true; route add default {gateway_ip} >/dev/null 2>&1 || true; printf 'nameserver 1.1.1.1\\n' > /etc/resolv.conf"
        )
        # FreeBSD nuageinit does not process write_files reliably; materialize flags and service in runcmd.
        if flag_dir and flag_files:
            q_fdir = shlex.quote(flag_dir.rstrip("/"))
            runcmd.append(f"mkdir -p {q_fdir}")
            for fname, fval in sorted(flag_files.items()):
                b64 = base64.b64encode((fval.strip() + "\n").encode("utf-8")).decode("ascii")
                q_fpath = shlex.quote(f"{flag_dir.rstrip('/')}/{fname}")
                runcmd.append(f"printf '%s' {shlex.quote(b64)} | b64decode -r > {q_fpath} && chmod 0644 {q_fpath}")
        if service_script.strip():
            guest_srv = service_script.replace('("127.0.0.1", port)', '("0.0.0.0", port)')
            b64_srv = base64.b64encode(guest_srv.encode("utf-8")).decode("ascii")
            runcmd.append(
                f"mkdir -p /opt/polyctf/app && printf '%s' {shlex.quote(b64_srv)} | b64decode -r > /opt/polyctf/app/server.py && chmod 0755 /opt/polyctf/app/server.py"
            )
    elif os_id == "debian":
        runcmd.append(
            f"_if=$(ip -o link show | awk -F': ' '$2 != \"lo\" {{ sub(/@.*/, \"\", $2); print $2; exit }}'); ip addr replace {guest_ip}/24 dev \"${{_if:-enp0s2}}\" 2>/dev/null || true; ip link set \"${{_if:-enp0s2}}\" up 2>/dev/null || true; ip route replace default via {gateway_ip} 2>/dev/null || true; printf 'nameserver 1.1.1.1\\n' > /etc/resolv.conf"
        )
    else:
        runcmd.append(
            f"_if=$(ip -o link show | awk -F': ' '$2 != \"lo\" {{ sub(/@.*/, \"\", $2); print $2; exit }}'); [ -n \"$_if\" ] && printf 'auto lo\\niface lo inet loopback\\n\\nauto %s\\niface %s inet static\\n  address %s/24\\n  gateway %s\\n' \"$_if\" \"$_if\" '{guest_ip}' '{gateway_ip}' > /etc/network/interfaces; printf 'nameserver 1.1.1.1\\n' > /etc/resolv.conf; rc-service networking restart >/dev/null 2>&1 || service networking restart >/dev/null 2>&1 || true; ip addr replace {guest_ip}/24 dev \"${{_if:-eth0}}\" 2>/dev/null || true; ip link set \"${{_if:-eth0}}\" up 2>/dev/null || true; ip route replace default via {gateway_ip} 2>/dev/null || true"
        )
    if attackbox_profile:
        runcmd.append("mkdir -p /opt/loot && chmod 0755 /opt/loot")
        if target_ip:
            runcmd.append(
                f"grep -q '[[:space:]]target$' /etc/hosts 2>/dev/null || printf '%s target\\n' {shlex.quote(target_ip)} >> /etc/hosts"
            )
        runcmd.append(
            f"mkdir -p /home/{user}/.local/share/shell && chown -R {q_user} /home/{q_user}/.local 2>/dev/null || true"
        )
    runcmd.extend(
        [
            f"sed -i -e 's/^{user}:!/{user}:*/' -e 's/^root:!/root:*/' /etc/shadow 2>/dev/null || true",
            f"mkdir -p /home/{user}/.ssh && chmod 700 /home/{user}/.ssh && printf '%s\\n' {shlex.quote(pubkey)} > /home/{user}/.ssh/authorized_keys && chmod 600 /home/{user}/.ssh/authorized_keys && chown -R {q_user}:{q_user} /home/{q_user}/.ssh 2>/dev/null || chown -R {q_user} /home/{q_user}/.ssh 2>/dev/null || true",
            "if [ -x /etc/rc.d/sshd ]; then sysrc sshd_enable=YES >/dev/null 2>&1 || true; service sshd restart >/dev/null 2>&1 || service sshd onestart >/dev/null 2>&1 || true; elif [ -x /etc/init.d/sshd ]; then rc-update add sshd default >/dev/null 2>&1 || true; rc-service sshd restart >/dev/null 2>&1 || rc-service sshd start >/dev/null 2>&1 || true; elif command -v systemctl >/dev/null 2>&1; then systemctl enable --now ssh >/dev/null 2>&1 || systemctl restart ssh >/dev/null 2>&1 || true; fi",
        ]
    )
    if service_script.strip():
        env_flag = f"POLYCTF_FLAG_DIR={shlex.quote(flag_dir)} " if flag_dir else ""
        if os_id == "alpine":
            runcmd.append(
                "command -v python3 >/dev/null 2>&1 || apk add --no-cache python3 >/tmp/polyctf-apk.log 2>&1 || true"
            )
        elif os_id == "freebsd":
            runcmd.append(
                "PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin; export PATH; command -v python3 >/dev/null 2>&1 || pkg install -y python3 >/tmp/polyctf-pkg.log 2>&1 || true"
            )
        runcmd.append(
            f"PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin; export PATH; nohup env {env_flag}python3 /opt/polyctf/app/server.py >/tmp/polyctf-svc.log 2>&1 &"
        )
    lines.append("runcmd:")
    for cmd_str in runcmd:
        lines.append(f"  - {json.dumps(cmd_str)}")
    user_data = "\n".join(lines) + "\n"
    meta_data = f"instance-id: {vm_name}\nlocal-hostname: {vm_name}\n"
    if os_id == "freebsd":
        net_cfg = (
            "version: 2\n"
            "ethernets:\n"
            "  net0:\n"
            "    match:\n"
            '      name: "vtnet0"\n'
            "    addresses:\n"
            f"      - {guest_ip}/24\n"
            f"    gateway4: {gateway_ip}\n"
            "    nameservers:\n"
            "      addresses:\n"
            "        - 1.1.1.1\n"
        )
    else:
        net_cfg = (
            "version: 2\n"
            "ethernets:\n"
            "  eth0:\n"
            "    dhcp4: false\n"
            f"    addresses: ['{guest_ip}/24']\n"
            "    routes:\n"
            f"      - to: default\n        via: {gateway_ip}\n"
            "    nameservers:\n"
            "      addresses: ['1.1.1.1']\n"
        )
    payloads = {
        "meta-data": meta_data.encode("utf-8"),
        "user-data": user_data.encode("utf-8"),
        "network-config": net_cfg.encode("utf-8"),
    }
    _, backend = build_seed_iso(payloads, dest_iso)
    return dest_iso, backend


def wait_for_ssh(
    user: str,
    host_ip: str,
    priv_key: Path,
    proc: subprocess.Popen[bytes] | None = None,
    timeout: int = 90,
) -> bool:
    """Wait until host_ip:22 accepts authenticated SSH with priv_key."""
    deadline = time.monotonic() + max(5, timeout)
    while time.monotonic() < deadline:
        if proc is not None and proc.poll() is not None:
            return False
        if _tcp_open(host_ip, 22, timeout=1.0):
            try:
                res = subprocess.run(
                    [
                        "ssh",
                        "-i",
                        str(priv_key),
                        "-o",
                        "IdentitiesOnly=yes",
                        "-o",
                        "BatchMode=yes",
                        "-o",
                        "ConnectTimeout=3",
                        "-o",
                        "StrictHostKeyChecking=no",
                        "-o",
                        "UserKnownHostsFile=/dev/null",
                        "-o",
                        "LogLevel=ERROR",
                        f"{user}@{host_ip}",
                        "true",
                    ],
                    check=False,
                    capture_output=True,
                    timeout=6,
                )
                if res.returncode == 0:
                    return True
            except (OSError, subprocess.SubprocessError):
                pass
        time.sleep(1.0)
    return False


def _tcp_open(host: str, port: int, timeout: float = 1.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def destroy_bhyve_vm(vm_name: str, tap_name: str = "", pid: int | None = None) -> bool:
    """Force-stop a bhyve VM, destroy /dev/vmm entry, and delete its tap interface."""
    clean_name = validate_identifier(vm_name, "vm_name")
    priv = detect_priv_prefix()
    stopped = False
    if pid and pid > 0:
        try:
            subprocess.run([*priv, "kill", "-TERM", str(pid)], check=False, capture_output=True, timeout=5)
            stopped = True
        except (OSError, subprocess.SubprocessError):
            pass
    vmm_dev = Path(f"/dev/vmm/{clean_name}")
    if vmm_dev.exists():
        subprocess.run(
            [*priv, "bhyvectl", "--destroy", f"--vm={clean_name}"],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
        stopped = True
    if tap_name:
        destroy_tap(priv, tap_name)
    return stopped


def launch_bhyve_instance(
    vm_name: str,
    raw_disk: Path,
    seed_iso: Path,
    log_path: Path,
    mac: str,
    ram_mb: int = 1024,
    cpus: int = 2,
    firmware: Path = DEFAULT_UEFI_FIRMWARE,
) -> dict[str, Any]:
    """Launch a real FreeBSD bhyve VM attached to vm-public with log capture."""
    clean_name = validate_identifier(vm_name, "vm_name")
    priv = detect_priv_prefix()
    if not firmware.is_file():
        raise FileNotFoundError(f"Firmware UEFI do bhyve não encontrado: {firmware}")
    bridge, gateway_ip = detect_bridge_and_gateway(priv)
    tap_name = create_tap_on_bridge(priv, bridge)
    # Clean any stale vmm slot with the same name before boot.
    if Path(f"/dev/vmm/{clean_name}").exists():
        subprocess.run(
            [*priv, "bhyvectl", "--destroy", f"--vm={clean_name}"],
            check=False,
            capture_output=True,
            timeout=10,
        )
    nmdm_a = f"/dev/nmdm-{clean_name}-A"
    cmd = [
        *priv,
        "bhyve",
        "-A",
        "-H",
        "-P",
        "-w",
        "-c",
        str(max(1, min(int(cpus), 8))),
        "-m",
        f"{max(512, min(int(ram_mb), 8192))}M",
        "-s",
        "0:0,hostbridge",
        "-s",
        f"2:0,virtio-net,{tap_name},mac={mac}",
        "-s",
        f"3:0,virtio-blk,{raw_disk}",
        "-s",
        f"4:0,ahci-cd,{seed_iso}",
        "-s",
        "31,lpc",
        "-l",
        "com1,stdio",
        "-l",
        f"bootrom,{firmware}",
        clean_name,
    ]
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_fp = log_path.open("wb")
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.DEVNULL,
        stdout=log_fp,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    return {
        "proc": proc,
        "pid": proc.pid,
        "cmd": cmd,
        "tap_name": tap_name,
        "bridge": bridge,
        "gateway_ip": gateway_ip,
        "serial_sock": f"/dev/nmdm-{clean_name}-B",
        "log_path": str(log_path),
    }
