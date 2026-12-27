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
        "oses": (
            "debian",
            "devuan",
            "rocky",
            "almalinux",
            "fedora",
            "alpine",
            "arch",
            "artix",
            "gentoo",
            "void",
            "chimera",
        ),
        "experimental": False,
        "requires_opt_in": True,
    },
    "freebsd": {
        "runtime": "jail",
        "oses": ("freebsd", "devuan", "alpine", "artix", "gentoo", "void", "chimera"),
        "experimental": False,
        "requires_opt_in": True,
    },
    "illumos": {
        "runtime": "zone",
        "oses": ("omnios", "devuan", "alpine", "artix", "gentoo", "void", "chimera"),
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
    "almalinux": {
        "tier": 2,
        "label": "Tier 2 (Functional/EPEL)",
        "pkg_manager": "dnf",
        "packages": ["nmap", "nmap-ncat", "socat", "python3", "curl", "gdb", "lldb", "binutils"],
        "notes": "RHEL-compatible ABI AttackBox supporting x86-64-v2 and x86-64-v3.",
    },
    "fedora": {
        "tier": 1,
        "label": "Tier 1 (Modern RPM)",
        "pkg_manager": "dnf",
        "packages": ["nmap", "nmap-ncat", "socat", "python3", "curl", "gdb", "lldb", "binutils", "radare2", "gobuster"],
        "notes": "Upstream RPM AttackBox with modern dnf5 and broad security tooling.",
    },
    "gentoo": {
        "tier": 2,
        "label": "Tier 2 (OpenRC/Binhost)",
        "pkg_manager": "emerge",
        "packages": ["net-analyzer/nmap", "net-misc/socat", "dev-lang/python", "net-misc/curl", "dev-debug/gdb", "sys-devel/binutils"],
        "notes": "OpenRC AttackBox using official Gentoo binhost packages.",
    },
    "void": {
        "tier": 2,
        "label": "Tier 2 (runit/XBPS)",
        "pkg_manager": "xbps-install",
        "packages": ["nmap", "socat", "python3", "curl", "gdb", "binutils", "radare2", "gobuster"],
        "notes": "Lightweight runit AttackBox with fast XBPS binary packages.",
    },
    "chimera": {
        "tier": 2,
        "label": "Tier 2 (dinit/musl/FreeBSD userland)",
        "pkg_manager": "apk",
        "packages": ["nmap", "socat", "python", "curl", "lldb", "llvm-binutils"],
        "notes": "Minimal musl + dinit + FreeBSD userland AttackBox powered by apk v3.",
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
    "windows": frozenset({
        "www.microsoft.com",
        "go.microsoft.com",
        "software-download.microsoft.com",
        "software.download.prss.microsoft.com",
        "fedorapeople.org",
        ".microsoft.com",
    }),
    "ubuntu": frozenset({
        "cloud-images.ubuntu.com",
        "releases.ubuntu.com",
        ".ubuntu.com",
        ".canonical.com",
    }),
    "debian": frozenset({
        "deb.debian.org",
        "cloud.debian.org",
        "cdimage.debian.org",
        ".debian.org",
    }),
    "devuan": frozenset({
        "deb.devuan.org",
        "pkgmaster.devuan.org",
        "files.devuan.org",
        ".devuan.org",
    }),
    "alpine": frozenset({
        "dl-cdn.alpinelinux.org",
        "cdn.alpinelinux.org",
        "alpinelinux.org",
        ".alpinelinux.org",
    }),
    "rocky": frozenset({
        "dl.rockylinux.org",
        "download.rockylinux.org",
        ".rockylinux.org",
    }),
    "almalinux": frozenset({
        "repo.almalinux.org",
        "mirror.almalinux.org",
        "raw.repo.almalinux.org",
        ".almalinux.org",
    }),
    "fedora": frozenset({
        "dl.fedoraproject.org",
        "download.fedoraproject.org",
        "fedorapeople.org",
        ".fedoraproject.org",
    }),
    "gentoo": frozenset({
        "distfiles.gentoo.org",
        ".gentoo.org",
    }),
    "void": frozenset({
        "repo-default.voidlinux.org",
        ".voidlinux.org",
    }),
    "chimera": frozenset({
        "repo.chimera-linux.org",
        ".chimera-linux.org",
    }),
    "arch": frozenset({
        "geo.mirror.pkgbuild.com",
        "mirror.pkgbuild.com",
        ".pkgbuild.com",
        ".archlinux.org",
    }),
    "artix": frozenset({
        "iso.artixlinux.org",
        "mirrors.dotsrc.org",
        ".artixlinux.org",
        ".dotsrc.org",
    }),
    "freebsd": frozenset({
        "download.freebsd.org",
        "www.freebsd.org",
        ".freebsd.org",
    }),
    "openbsd": frozenset({
        "cdn.openbsd.org",
        "ftp.openbsd.org",
        ".openbsd.org",
    }),
    "netbsd": frozenset({
        "cdn.netbsd.org",
        "ftp.netbsd.org",
        ".netbsd.org",
    }),
    "omnios": frozenset({
        "downloads.omnios.org",
        ".omnios.org",
    }),
    "kali": frozenset({
        "cdimage.kali.org",
        "http.kali.org",
        "kali.download",
        ".kali.download",
        ".kali.org",
    }),
    "amazonlinux": frozenset({
        "cdn.amazonlinux.com",
        ".amazonlinux.com",
    }),
    "oraclelinux": frozenset({
        "yum.oracle.com",
        ".oracle.com",
        ".oraclecloud.com",
    }),
    "azurelinux": frozenset({
        "aka.ms",
        "github.com",
        ".githubusercontent.com",
        ".microsoft.com",
    }),
    "flatcar": frozenset({
        "stable.release.flatcar-linux.net",
        ".flatcar-linux.net",
    }),
    "talos": frozenset({
        "github.com",
        "factory.talos.dev",
        ".talos.dev",
        ".githubusercontent.com",
    }),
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
        "all_oses": list(ALL_OS_IDS),
        "os_roles": {k: list(v) for k, v in OS_ROLE_CATALOG.items()},
        "os_metadata": {k: dict(v) for k, v in OS_METADATA.items()},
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
        "almalinux",
        "fedora",
        "gentoo",
        "void",
        "chimera",
        "arch",
        "artix",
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

ALL_OS_IDS: tuple[str, ...] = (
    OS_ROLE_CATALOG["global"]
    + OS_ROLE_CATALOG["attackbox_only"]
    + OS_ROLE_CATALOG["target_only"]
)

OS_METADATA: dict[str, dict[str, Any]] = {
    "windows": {
        "family": "windows",
        "init": "windows-scm",
        "min_isa": "x86-64-v2",
        "isa_profiles": {"x86_64": "x86-64-v2", "arm64": "armv8.1-a", "riscv64": None},
        "role": "global",
        "label": "Windows",
    },
    "ubuntu": {
        "family": "linux",
        "init": "systemd",
        "min_isa": "x86-64-v1",
        "isa_profiles": {"x86_64": "x86-64-v1", "arm64": "armv8.0-a", "riscv64": "rva23"},
        "role": "global",
        "label": "Ubuntu",
    },
    "debian": {
        "family": "linux",
        "init": "systemd",
        "min_isa": "x86-64-v1",
        "isa_profiles": {"x86_64": "x86-64-v1", "arm64": "armv8.0-a", "riscv64": "rva20"},
        "role": "global",
        "label": "Debian",
    },
    "devuan": {
        "family": "linux",
        "init": "non-systemd",
        "min_isa": "x86-64-v1",
        "isa_profiles": {"x86_64": "x86-64-v1", "arm64": "armv8.0-a", "riscv64": None},
        "role": "global",
        "label": "Devuan",
    },
    "alpine": {
        "family": "linux",
        "init": "non-systemd",
        "min_isa": "x86-64-v1",
        "isa_profiles": {"x86_64": "x86-64-v1", "arm64": "armv8.0-a", "riscv64": "rva20"},
        "role": "global",
        "label": "Alpine Linux",
    },
    "rocky": {
        "family": "linux",
        "init": "systemd",
        "min_isa": "x86-64-v3",
        "isa_profiles": {"x86_64": "x86-64-v3", "arm64": "armv8.0-a", "riscv64": "rva20"},
        "role": "global",
        "label": "Rocky Linux",
    },
    "almalinux": {
        "family": "linux",
        "init": "systemd",
        "min_isa": "x86-64-v3",
        "isa_profiles": {"x86_64": "x86-64-v3", "arm64": "armv8.0-a", "riscv64": None},
        "role": "global",
        "label": "AlmaLinux",
    },
    "fedora": {
        "family": "linux",
        "init": "systemd",
        "min_isa": "x86-64-v1",
        "isa_profiles": {"x86_64": "x86-64-v1", "arm64": "armv8.0-a", "riscv64": None},
        "role": "global",
        "label": "Fedora",
    },
    "gentoo": {
        "family": "linux",
        "init": "non-systemd",
        "min_isa": "x86-64-v1",
        "isa_profiles": {"x86_64": "x86-64-v1", "arm64": "armv8.0-a", "riscv64": "rva20"},
        "role": "global",
        "label": "Gentoo Linux",
    },
    "void": {
        "family": "linux",
        "init": "non-systemd",
        "min_isa": "x86-64-v1",
        "isa_profiles": {"x86_64": "x86-64-v1", "arm64": "armv8.0-a", "riscv64": None},
        "role": "global",
        "label": "Void Linux",
    },
    "chimera": {
        "family": "linux",
        "init": "non-systemd",
        "min_isa": "x86-64-v1",
        "isa_profiles": {"x86_64": "x86-64-v1", "arm64": "armv8.0-a", "riscv64": "rva20"},
        "role": "global",
        "label": "Chimera Linux",
    },
    "arch": {
        "family": "linux",
        "init": "systemd",
        "min_isa": "x86-64-v1",
        "isa_profiles": {"x86_64": "x86-64-v1", "arm64": None, "riscv64": None},
        "role": "global",
        "label": "Arch Linux",
    },
    "artix": {
        "family": "linux",
        "init": "non-systemd",
        "min_isa": "x86-64-v1",
        "isa_profiles": {"x86_64": "x86-64-v1", "arm64": None, "riscv64": None},
        "role": "global",
        "label": "Artix Linux",
    },
    "freebsd": {
        "family": "bsd",
        "init": "non-systemd",
        "min_isa": "x86-64-v1",
        "isa_profiles": {"x86_64": "x86-64-v1", "arm64": "armv8.0-a", "riscv64": "rva20"},
        "role": "global",
        "label": "FreeBSD",
    },
    "openbsd": {
        "family": "bsd",
        "init": "non-systemd",
        "min_isa": "x86-64-v1",
        "isa_profiles": {"x86_64": "x86-64-v1", "arm64": "armv8.0-a", "riscv64": "rva20"},
        "role": "global",
        "label": "OpenBSD",
    },
    "netbsd": {
        "family": "bsd",
        "init": "non-systemd",
        "min_isa": "x86-64-v1",
        "isa_profiles": {"x86_64": "x86-64-v1", "arm64": "armv8.0-a", "riscv64": "rva20"},
        "role": "global",
        "label": "NetBSD",
    },
    "omnios": {
        "family": "illumos",
        "init": "non-systemd",
        "min_isa": "x86-64-v1",
        "isa_profiles": {"x86_64": "x86-64-v1", "arm64": None, "riscv64": None},
        "role": "global",
        "label": "OmniOS",
    },
    "kali": {
        "family": "linux",
        "init": "systemd",
        "min_isa": "x86-64-v1",
        "isa_profiles": {"x86_64": "x86-64-v1", "arm64": "armv8.0-a", "riscv64": None},
        "role": "attackbox_only",
        "label": "Kali Linux",
    },
    "amazonlinux": {
        "family": "linux",
        "init": "systemd",
        "min_isa": "x86-64-v2",
        "isa_profiles": {"x86_64": "x86-64-v2", "arm64": "armv8.0-a", "riscv64": None},
        "role": "target_only",
        "label": "Amazon Linux",
    },
    "oraclelinux": {
        "family": "linux",
        "init": "systemd",
        "min_isa": "x86-64-v3",
        "isa_profiles": {"x86_64": "x86-64-v3", "arm64": "armv8.0-a", "riscv64": None},
        "role": "target_only",
        "label": "Oracle Linux",
    },
    "azurelinux": {
        "family": "linux",
        "init": "systemd",
        "min_isa": "x86-64-v1",
        "isa_profiles": {"x86_64": "x86-64-v1", "arm64": "armv8.0-a", "riscv64": None},
        "role": "target_only",
        "label": "Azure Linux",
    },
    "flatcar": {
        "family": "linux",
        "init": "systemd",
        "min_isa": "x86-64-v1",
        "isa_profiles": {"x86_64": "x86-64-v1", "arm64": "armv8.0-a", "riscv64": None},
        "role": "target_only",
        "label": "Flatcar Linux",
    },
    "talos": {
        "family": "linux",
        "init": "systemd",
        "min_isa": "x86-64-v1",
        "isa_profiles": {"x86_64": "x86-64-v1", "arm64": "armv8.0-a", "riscv64": None},
        "role": "target_only",
        "label": "Talos Linux",
    },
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
        "homelab": "Home Lab",
        "vps": "VPS",
        "cloud": "Cloud",
        "edge": "Edge",
    },
    "craft": {
        "artesanal": "Artesanal",
        "ia-generativa": "IA Generativa",
        "corporativo": "Corporativo",
    },
    "lifecycle": {
        "persistente": "Persistente",
        "efemero": "Efêmero",
        "com-drift": "Desvio de Configuração",
    },
    "stack_family": {
        "classica": "Stack Clássica",
        "moderna": "Stack Moderna",
        "legada": "Stack Legada",
        "nativo": "Nativo",
        "sistema": "Sistema",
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
