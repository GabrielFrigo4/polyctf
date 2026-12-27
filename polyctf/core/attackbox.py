"""Disposable multi-OS AttackBox planner and NoCloud user-data renderer."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from polyctf.core.catalog import ATTACKBOX_TIERS, CONTAINER_PROFILES, VM_OS_IDS, normalize_os_id
from polyctf.core.cloudinit import build_ssh_bootstrap_script
from polyctf.core.hypervisor import default_vm_runtime
from polyctf.core.security import PolyCTFSecurityError, validate_identifier, validate_port


@dataclass(frozen=True)
class AttackBoxSpec:
    """Specification for an isolated disposable AttackBox targeting a challenge lab."""

    os_id: str
    mode: str
    runtime: str
    ram_mb: int = 1024
    cpus: int = 2
    arena_ip: str = "10.77.0.2/24"
    target_ip: str = "10.77.0.10"


def render_attackbox_userdata(
    os_id: str,
    arena_ip: str = "10.77.0.2/24",
    ssh_authorized_keys: list[str] | None = None,
    install_packages: bool = True,
) -> str:
    """Render cloud-config YAML configuring an isolated AttackBox arena interface."""
    clean_os = normalize_os_id(os_id)
    meta = ATTACKBOX_TIERS.get(clean_os, {})
    packages = meta.get("packages", [])
    ip_addr = arena_ip.strip() or "10.77.0.2/24"
    clean_keys = [k.strip() for k in (ssh_authorized_keys or []) if k and k.strip()]
    lines = [
        "#cloud-config",
        f"hostname: polyctf-attackbox-{clean_os}",
        "package_update: false",
        "package_upgrade: false",
    ]
    if clean_keys:
        lines.append("ssh_authorized_keys:")
        for key in clean_keys:
            lines.append(f"  - {key}")
    if install_packages and packages:
        lines.append("packages:")
        for pkg in packages:
            lines.append(f"  - {pkg}")
    ssh_boot = build_ssh_bootstrap_script(clean_keys, default_user=clean_os)
    q_ssh_boot = '"' + ssh_boot.replace("\\", "\\\\").replace('"', '\\"') + '"'
    lines.extend(
        [
            "runcmd:",
            "  - mkdir -p /opt/loot",
            "  - \"grep -q ' target$' /etc/hosts 2>/dev/null || printf '10.77.0.10 target\\n' >> /etc/hosts\"",
            f"  - \"if command -v ip >/dev/null 2>&1; then ip addr add {ip_addr} dev eth1 2>/dev/null || true; ip link set eth1 up 2>/dev/null || true; fi\"",
            f"  - {q_ssh_boot}",
        ]
    )
    return "\n".join(lines) + "\n"


def format_attackbox_commands(
    ssh_port: int,
    os_id: str,
    mode: str,
    runtime: str,
    instance_name: str,
) -> tuple[str, str]:
    """Return (ssh_command, console_command) for accessing an AttackBox instance."""
    clean_port = validate_port(ssh_port, "ssh_port")
    clean_os = normalize_os_id(os_id)
    clean_name = validate_identifier(instance_name, "instance_name")
    null_hosts = "NUL" if os.name == "nt" else "/dev/null"
    ssh_command = f"ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile={null_hosts} -p {clean_port} {clean_os}@127.0.0.1"
    rt = runtime.strip().lower()
    if mode.strip().lower() == "container":
        if rt == "incus":
            console_command = f"incus exec {clean_name} -- /bin/sh"
        elif rt in ("jail", "bastille"):
            console_command = f"jexec {clean_name} /bin/sh"
        elif rt in ("zone", "lxzone", "zadm"):
            console_command = f"zlogin {clean_name}"
        else:
            console_command = ssh_command
    elif rt == "bhyve":
        console_command = f"cu -l /dev/nmdm-{clean_name}-B"
    elif rt == "vmm":
        console_command = f"vmctl console {clean_name}"
    else:
        console_command = f"qemu-monitor/serial ({clean_name}.serial.sock)"
    return (ssh_command, console_command)


def build_attackbox_plan(
    os_id: str,
    mode: str,
    host_os: str,
    allow_system_containers: bool = False,
) -> dict[str, Any]:
    """Build a validated launch plan for a disposable AttackBox VM or container."""
    clean_os = normalize_os_id(os_id)
    clean_mode = mode.strip().lower()
    if clean_os not in ATTACKBOX_TIERS:
        raise PolyCTFSecurityError(f"Unsupported AttackBox OS: {clean_os!r}")
    if clean_mode not in ("vm", "container"):
        raise PolyCTFSecurityError(f"Invalid AttackBox mode: {mode!r}; use 'vm' or 'container'")

    tier_info = ATTACKBOX_TIERS[clean_os]
    if clean_mode == "container":
        if not allow_system_containers:
            raise PolyCTFSecurityError(
                "Container AttackBox requires allow_system_containers=True"
            )
        profile = CONTAINER_PROFILES.get(host_os)
        if profile is None or clean_os not in profile["oses"]:
            raise PolyCTFSecurityError(
                f"OS {clean_os!r} is not supported as a system container on host {host_os!r}"
            )
        runtime = str(profile["runtime"])
        experimental = bool(profile["experimental"])
    else:
        if clean_os not in VM_OS_IDS:
            raise PolyCTFSecurityError(
                f"OS {clean_os!r} is not available in the VM track"
            )
        runtime = default_vm_runtime(host_os)
        experimental = False

    spec = AttackBoxSpec(os_id=clean_os, mode=clean_mode, runtime=runtime)
    return {
        "os_id": spec.os_id,
        "mode": spec.mode,
        "runtime": spec.runtime,
        "host_os": host_os,
        "experimental": experimental,
        "tier": tier_info["tier"],
        "tier_label": tier_info["label"],
        "pkg_manager": tier_info["pkg_manager"],
        "packages": list(tier_info["packages"]),
        "notes": tier_info["notes"],
        "arena_ip": spec.arena_ip,
        "target_ip": spec.target_ip,
        "userdata": render_attackbox_userdata(spec.os_id, spec.arena_ip),
    }


def default_attackbox_plan(host_os: str) -> tuple[str, str]:
    """Return the container-first (mode, os_id) AttackBox default for a host OS."""
    clean_host = host_os.strip().lower()
    if clean_host == "linux":
        return ("container", "debian")
    if clean_host == "freebsd":
        return ("container", "devuan")
    return ("vm", "debian")
