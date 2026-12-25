"""Canonical PolyCTF OS catalog, container profiles, AttackBox tiers, and defaults."""

from __future__ import annotations

from typing import Any

from polyctf.core.security import validate_identifier

VM_OS_IDS: tuple[str, ...] = (
    "debian",
    "rocky",
    "alpine",
    "freebsd",
    "openbsd",
    "netbsd",
    "omnios",
)

CONTAINER_PROFILES: dict[str, dict[str, Any]] = {
    "linux": {
        "runtime": "incus",
        "oses": ("debian", "rocky", "alpine"),
        "experimental": False,
        "requires_opt_in": True,
    },
    "freebsd": {
        "runtime": "jail",
        "oses": ("freebsd", "devuan", "alpine"),
        "experimental": False,
        "requires_opt_in": True,
    },
    "illumos": {
        "runtime": "zone",
        "oses": ("omnios", "devuan", "alpine"),
        "experimental": False,
        "requires_opt_in": True,
    },
}

SECTIONS: tuple[str, ...] = ("containers", "vms", "specialized", "binexp")

HOST_SUPPORT_TIERS: dict[str, tuple[str, ...]] = {
    "class_1": ("freebsd", "linux", "windows"),
    "class_2": ("openbsd", "netbsd", "illumos", "macos"),
}

ATTACKBOX_TIERS: dict[str, dict[str, Any]] = {
    "debian": {
        "tier": 1,
        "label": "Tier 1 (Complete)",
        "pkg_manager": "apt-get",
        "packages": [
            "nmap",
            "netcat-openbsd",
            "socat",
            "python3",
            "curl",
            "gdb",
            "lldb",
            "binutils",
            "radare2",
            "rizin",
            "ffuf",
            "gobuster",
            "sqlmap",
            "hydra",
            "python3-pwntools",
            "checksec",
        ],
        "notes": "Default recommended AttackBox with full native apt tooling.",
    },
    "devuan": {
        "tier": 1,
        "label": "Tier 1 (Complete)",
        "pkg_manager": "apt-get",
        "packages": [
            "nmap",
            "netcat-openbsd",
            "socat",
            "python3",
            "curl",
            "gdb",
            "lldb",
            "binutils",
            "radare2",
            "rizin",
            "ffuf",
            "gobuster",
            "sqlmap",
            "hydra",
            "python3-pwntools",
            "checksec",
        ],
        "notes": "Debian-compatible OpenRC AttackBox ideal for Linuxulator and LX Zone.",
    },
    "rocky": {
        "tier": 2,
        "label": "Tier 2 (Functional/EPEL)",
        "pkg_manager": "dnf",
        "packages": [
            "nmap",
            "nmap-ncat",
            "socat",
            "python3",
            "curl",
            "gdb",
            "lldb",
            "binutils",
        ],
        "notes": "Pentest and RE extras require EPEL, pip, or external Go binaries.",
    },
    "alpine": {
        "tier": 2,
        "label": "Tier 2 (Lightweight/Partial)",
        "pkg_manager": "apk",
        "packages": [
            "nmap",
            "netcat-openbsd",
            "socat",
            "python3",
            "curl",
            "gdb",
            "lldb",
            "binutils",
            "radare2",
            "gobuster",
            "hydra",
        ],
        "notes": "Compact musl-based AttackBox; pwntools wheels may require build tools.",
    },
    "freebsd": {
        "tier": 2,
        "label": "Tier 2 (Strong BSD)",
        "pkg_manager": "pkg",
        "packages": [
            "nmap",
            "socat",
            "python3",
            "curl",
            "gdb",
            "binutils",
            "radare2",
            "gobuster",
            "hydra",
            "py311-pwntools",
        ],
        "notes": "Best native BSD AttackBox; lldb and nc ship in FreeBSD base.",
    },
    "openbsd": {
        "tier": 2,
        "label": "Tier 2 (Partial BSD)",
        "pkg_manager": "pkg_add",
        "packages": [
            "nmap",
            "socat",
            "python3",
            "curl",
            "gdb",
            "rizin",
            "gobuster",
            "hydra",
        ],
        "notes": "Hardened OpenBSD tooling; nc ships in base and no native pwntools.",
    },
    "netbsd": {
        "tier": 3,
        "label": "Tier 3 (Limited)",
        "pkg_manager": "pkgin",
        "packages": [
            "nmap",
            "socat",
            "python3",
            "curl",
        ],
        "notes": "Recommended as a target VM; gdb and binutils ship in NetBSD base.",
    },
    "omnios": {
        "tier": 3,
        "label": "Tier 3 (Limited)",
        "pkg_manager": "pkg",
        "packages": [
            "python3",
            "curl",
        ],
        "notes": "Recommended as a target VM/Zone; mdb and elfdump ship in illumos base.",
    },
}

DEFAULT_MITIGATIONS: dict[str, dict[str, str]] = {
    "debian": {
        "libc": "glibc",
        "allocator": "ptmalloc2",
        "aslr": "full (kernel.randomize_va_space=2)",
        "relro": "partial/full (gcc defaults)",
        "wx": "NX enabled",
        "extra": "stack-protector + PIE defaults",
    },
    "rocky": {
        "libc": "glibc",
        "allocator": "ptmalloc2",
        "aslr": "full (kernel.randomize_va_space=2)",
        "relro": "full + bind-now",
        "wx": "NX enabled",
        "extra": "SELinux enforcing + FORTIFY_SOURCE",
    },
    "alpine": {
        "libc": "musl",
        "allocator": "mallocng",
        "aslr": "full (kernel.randomize_va_space=2)",
        "relro": "full + bind-now",
        "wx": "NX enabled",
        "extra": "PIE + stack-protector-strong",
    },
    "freebsd": {
        "libc": "FreeBSD libc",
        "allocator": "jemalloc",
        "aslr": "enabled (kern.elf64.aslr.enable)",
        "relro": "supported (opt-in/base)",
        "wx": "wxneeded / NX",
        "extra": "Capsicum + stack-clash/PIE",
    },
    "openbsd": {
        "libc": "OpenBSD libc",
        "allocator": "otto malloc",
        "aslr": "always-on + random relink",
        "relro": "full + static PIE",
        "wx": "strict W^X",
        "extra": "pledge + unveil + retguard + pinsyscalls",
    },
    "netbsd": {
        "libc": "NetBSD libc",
        "allocator": "jemalloc",
        "aslr": "PaX ASLR",
        "relro": "partial/full",
        "wx": "PaX MPROTECT",
        "extra": "PaX Segvguard + FORTIFY",
    },
    "omnios": {
        "libc": "illumos libc",
        "allocator": "umem / libc malloc",
        "aslr": "enabled (sxadm aslr)",
        "relro": "partial/supported",
        "wx": "NX stack/heap (opt-in)",
        "extra": "Zones + privileges(7) + CTF/DTrace",
    },
}

ALLOWED_IMAGE_HOSTS: dict[str, frozenset[str]] = {
    "debian": frozenset({"deb.debian.org", "cloud.debian.org", "cdimage.debian.org"}),
    "rocky": frozenset({"dl.rockylinux.org", "download.rockylinux.org"}),
    "alpine": frozenset({"dl-cdn.alpinelinux.org", "alpinelinux.org"}),
    "freebsd": frozenset({"download.freebsd.org", "www.freebsd.org"}),
    "openbsd": frozenset({"cdn.openbsd.org", "ftp.openbsd.org"}),
    "netbsd": frozenset({"cdn.netbsd.org", "ftp.netbsd.org"}),
    "omnios": frozenset({"downloads.omnios.org"}),
    "devuan": frozenset({"deb.devuan.org", "pkgmaster.devuan.org"}),
}

_OS_ALIASES: dict[str, str] = {
    "debian64": "debian",
}


def normalize_os_id(os_id: str) -> str:
    """Validate and canonicalize an OS identifier (mapping legacy aliases)."""
    clean = validate_identifier(os_id, "os_id")
    return _OS_ALIASES.get(clean, clean)


def get_catalog_payload() -> dict[str, Any]:
    """Return a JSON-serializable snapshot of the PolyCTF OS and runtime catalog."""
    return {
        "vm_oses": list(VM_OS_IDS),
        "container_profiles": {
            host: {**cfg, "oses": list(cfg["oses"])}
            for host, cfg in CONTAINER_PROFILES.items()
        },
        "sections": list(SECTIONS),
        "host_support_tiers": {k: list(v) for k, v in HOST_SUPPORT_TIERS.items()},
        "attackbox_tiers": {
            os_id: {**meta, "packages": list(meta["packages"])}
            for os_id, meta in ATTACKBOX_TIERS.items()
        },
        "mitigations_defaults": {
            os_id: dict(meta) for os_id, meta in DEFAULT_MITIGATIONS.items()
        },
    }


OS_ROLE_CATALOG: dict[str, tuple[str, ...]] = {
    "global": (
        "windows",
        "ubuntu",
        "debian",
        "devuan",
        "alpine",
        "rocky",
        "freebsd",
        "openbsd",
        "netbsd",
        "omnios",
    ),
    "attackbox_only": ("kali",),
    "target_only": (
        "amazonlinux",
        "oraclelinux",
        "azurelinux",
        "flatcar",
        "talos",
    ),
}

RUNTIME_TAXONOMY: tuple[str, ...] = (
    "any",
    "vm",
    "container",
    "incus",
    "lxc",
    "podman",
    "docker",
    "jail",
    "jail-linux",
    "zone",
    "zone-lx",
)

INFRA_TAXONOMY: dict[str, dict[str, str]] = {
    "hosting": {
        "vps": "VPS",
        "cloud": "Nuvem",
        "paas": "PaaS",
        "shared": "Hospedagem Compartilhada",
        "homelab": "Laboratório Local",
    },
    "craft": {
        "ai-vibe": "Prototipado por IA",
        "ai-assisted": "Assistido por IA",
        "handcrafted-dev": "Código Manual",
        "artisan-sec": "Endurecido Manualmente",
        "enterprise-sec": "Padrão Corporativo",
    },
    "lifecycle": {
        "pet": "Servidor Persistente",
        "cattle": "Instância Efêmera",
        "drifted": "Configuração com Drift",
    },
}

DIFFICULTY_LABELS: dict[str, str] = {
    "sandbox": "Sandbox",
    "tutorial": "Tutorial",
    "easy": "Fácil",
    "medium": "Médio",
    "hard": "Difícil",
}

CONTENT_CLASSES: tuple[str, ...] = ("evergreen", "classico", "historico")
