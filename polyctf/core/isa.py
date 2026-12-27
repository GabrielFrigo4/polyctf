"""Pure-stdlib native host CPU architecture and ISA level detector."""

from __future__ import annotations

import platform
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

X86_64_V2_FEATURES: frozenset[str] = frozenset(
    {"cx16", "lahf_lm", "popcnt", "sse3", "sse4_1", "sse4_2", "ssse3"}
)
X86_64_V3_FEATURES: frozenset[str] = frozenset(
    {"avx", "avx2", "bmi1", "bmi2", "f16c", "fma", "lzcnt", "movbe", "xsave"}
)
X86_64_V4_FEATURES: frozenset[str] = frozenset(
    {"avx512f", "avx512bw", "avx512cd", "avx512dq", "avx512vl"}
)

X86_64_LEVEL_ORDER: tuple[str, ...] = ("x86-64-v1", "x86-64-v2", "x86-64-v3", "x86-64-v4")
ARM64_LEVEL_ORDER: tuple[str, ...] = ("armv8.0-a", "armv8.1-a", "armv8.2-a")
RISCV64_LEVEL_ORDER: tuple[str, ...] = ("riscv64", "rva20", "rva22", "rva23")
ISA_ORDER: dict[str, tuple[str, ...]] = {
    "x86_64": X86_64_LEVEL_ORDER,
    "arm64": ARM64_LEVEL_ORDER,
    "riscv64": ("rva20", "rva22", "rva23"),
}

_FLAG_ALIASES: dict[str, str] = {
    "pni": "sse3",
    "lahf": "lahf_lm",
    "sse4.1": "sse4_1",
    "sse4.2": "sse4_2",
    "sse41": "sse4_1",
    "sse42": "sse4_2",
    "abm": "lzcnt",
    "popcnt": "popcnt",
    "osxsave": "xsave",
    "avx512_f": "avx512f",
    "avx512_bw": "avx512bw",
    "avx512_cd": "avx512cd",
    "avx512_dq": "avx512dq",
    "avx512_vl": "avx512vl",
    "fma3": "fma",
    "bmi": "bmi1",
}


def normalize_isa_level(level: str) -> str:
    """Normalize ISA level strings into canonical lowercase tokens."""
    raw = str(level or "").strip().lower().replace("_", "-")
    aliases = {
        "x86-64": "x86-64-v1",
        "amd64": "x86-64-v1",
        "x64": "x86-64-v1",
        "x86-64-v1": "x86-64-v1",
        "x86-64-v2": "x86-64-v2",
        "x86-64-v3": "x86-64-v3",
        "x86-64-v4": "x86-64-v4",
        "aarch64": "arm64",
        "arm64": "arm64",
        "armv8.0-a": "armv8.0-a",
        "armv8.1-a": "armv8.1-a",
        "armv8.2-a": "armv8.2-a",
        "riscv64": "riscv64",
        "rv64": "riscv64",
        "rva20": "rva20",
        "rva22": "rva22",
        "rva23": "rva23",
    }
    return aliases.get(raw, raw)


def _normalize_feature_tokens(tokens: list[str] | set[str]) -> set[str]:
    out: set[str] = set()
    for tok in tokens:
        clean = tok.strip().lower().strip(",;()[]<>")
        if not clean:
            continue
        out.add(clean)
        if clean in _FLAG_ALIASES:
            out.add(_FLAG_ALIASES[clean])
        if clean.startswith("sse4."):
            out.add(clean.replace(".", "_"))
    return out


def compute_x86_64_isa_level(features: set[str] | list[str]) -> tuple[str, list[str]]:
    """Compute highest supported x86-64 psABI level from normalized CPU feature flags."""
    norm = _normalize_feature_tokens(features)
    supported = ["x86-64-v1"]
    if X86_64_V2_FEATURES.issubset(norm):
        supported.append("x86-64-v2")
        if X86_64_V3_FEATURES.issubset(norm):
            supported.append("x86-64-v3")
            if X86_64_V4_FEATURES.issubset(norm):
                supported.append("x86-64-v4")
    return supported[-1], supported


def compute_riscv64_isa_level(isa_text: str | set[str] | list[str]) -> tuple[str, list[str]]:
    """Compute highest supported RISC-V profile level (riscv64/rva20/rva22/rva23)."""
    if isinstance(isa_text, str):
        raw = isa_text.strip().lower()
        tokens = set(re.split(r"[\s,_]+", raw))
        if raw.startswith("rv64"):
            base_part = raw.split("_", 1)[0][4:]
            if "i" in base_part and "m" in base_part and "a" in base_part and "f" in base_part and "d" in base_part and "c" in base_part:
                tokens.add("gc")
            if "v" in base_part:
                tokens.add("v")
    else:
        tokens = {str(t).strip().lower() for t in isa_text if str(t).strip()}

    supported = ["riscv64"]
    if "rva23" in tokens or "rva23u64" in tokens or ("v" in tokens and "zba" in tokens and "zbb" in tokens and "zbs" in tokens):
        supported.extend(["rva20", "rva22", "rva23"])
    elif "rva22" in tokens or "rva22u64" in tokens or ("zba" in tokens and "zbb" in tokens and "zbs" in tokens):
        supported.extend(["rva20", "rva22"])
    elif "rva20" in tokens or "rva20u64" in tokens or "gc" in tokens or {"m", "a", "f", "d", "c"}.issubset(tokens):
        supported.append("rva20")
    return supported[-1], supported


def _normalize_arch(raw_arch: str) -> str:
    low = (raw_arch or "").strip().lower()
    if low in ("x86_64", "amd64", "x64", "i686", "x86"):
        return "x86_64"
    if low in ("aarch64", "arm64", "armv8", "armv9"):
        return "arm64"
    if low.startswith("riscv64") or low == "rv64":
        return "riscv64"
    return low or "unknown"


def parse_proc_cpuinfo(text: str, arch_hint: str = "") -> dict[str, Any]:
    """Deterministically parse Linux /proc/cpuinfo text into arch, isa_level, and features."""
    flags: set[str] = set()
    model = ""
    isa_line = ""
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        k = key.strip().lower()
        v = value.strip()
        if k in ("flags", "features") and v:
            flags.update(_normalize_feature_tokens(v.split()))
        elif k == "isa" and v and not isa_line:
            isa_line = v
        elif k in ("model name", "hardware", "cpu") and v and not model:
            model = v

    arch = _normalize_arch(arch_hint)
    if arch == "unknown":
        if isa_line.lower().startswith("rv64"):
            arch = "riscv64"
        elif "lm" in flags or "sse2" in flags or "avx2" in flags:
            arch = "x86_64"
        elif "asimd" in flags or "neon" in flags or "fp" in flags:
            arch = "arm64"

    if arch == "x86_64":
        level, supported = compute_x86_64_isa_level(flags)
        return {
            "arch": "x86_64",
            "isa_level": level,
            "features": sorted(flags),
            "detail": model or f"Linux /proc/cpuinfo ({level})",
            "supported_levels": supported,
        }
    if arch == "arm64":
        return {
            "arch": "arm64",
            "isa_level": "arm64",
            "features": sorted(flags),
            "detail": model or "ARM64 CPU",
            "supported_levels": ["arm64"],
        }
    if arch == "riscv64":
        level, supported = compute_riscv64_isa_level(isa_line or flags)
        return {
            "arch": "riscv64",
            "isa_level": level,
            "features": sorted(flags | ({isa_line} if isa_line else set())),
            "detail": model or isa_line or "RISC-V 64 CPU",
            "supported_levels": supported,
        }
    return {
        "arch": arch,
        "isa_level": arch,
        "features": sorted(flags),
        "detail": model or "Unknown CPU",
        "supported_levels": [arch] if arch != "unknown" else [],
    }


_CPU_FEATURE_PREFIXES: tuple[str, ...] = (
    "machdep.cpu.",
    "features",
    "amd features",
    "structured extended features",
    "cpu0:",
)


def parse_sysctl_output(text: str, os_name: str = "freebsd", arch_hint: str = "x86_64") -> dict[str, Any]:
    """Deterministically parse FreeBSD/OpenBSD/NetBSD sysctl or dmesg feature lines."""
    arch = _normalize_arch(arch_hint)
    model = ""
    raw_tokens: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("hw.model:") or stripped.startswith("hw.model="):
            model = re.split(r"[:=]", stripped, maxsplit=1)[1].strip()
            continue
        if stripped.startswith("CPU:") and not model:
            model = stripped[4:].strip()
            continue
        low = stripped.lower()
        if not low.startswith(_CPU_FEATURE_PREFIXES):
            continue
        for match in re.findall(r"<([^>]+)>", stripped):
            raw_tokens.extend(match.split(","))
        if "features" in low and ":" in stripped:
            rhs = stripped.split(":", 1)[1]
            raw_tokens.extend(re.split(r"[\s,]+", rhs))
        elif "avx" in low or "sse4" in low:
            raw_tokens.extend(re.split(r"[\s,]+", stripped))

    features = _normalize_feature_tokens(raw_tokens)
    if arch == "x86_64":
        level, supported = compute_x86_64_isa_level(features)
        return {
            "arch": "x86_64",
            "isa_level": level,
            "features": sorted(features),
            "detail": model or f"{os_name} sysctl ({level})",
            "supported_levels": supported,
        }
    if arch == "arm64":
        return {
            "arch": "arm64",
            "isa_level": "arm64",
            "features": sorted(features),
            "detail": model or f"{os_name} ARM64",
            "supported_levels": ["arm64"],
        }
    if arch == "riscv64":
        level, supported = compute_riscv64_isa_level(features)
        return {
            "arch": "riscv64",
            "isa_level": level,
            "features": sorted(features),
            "detail": model or f"{os_name} RISC-V 64",
            "supported_levels": supported,
        }
    return {
        "arch": arch,
        "isa_level": arch,
        "features": sorted(features),
        "detail": model or f"{os_name} CPU",
        "supported_levels": [arch] if arch != "unknown" else [],
    }


def parse_isainfo_output(text: str, arch_hint: str = "x86_64") -> dict[str, Any]:
    """Deterministically parse illumos isainfo -v output."""
    tokens = _normalize_feature_tokens(re.split(r"[\s,]+", text))
    arch = _normalize_arch(arch_hint)
    if arch == "x86_64" or "amd64" in tokens:
        level, supported = compute_x86_64_isa_level(tokens)
        return {
            "arch": "x86_64",
            "isa_level": level,
            "features": sorted(tokens),
            "detail": f"illumos isainfo ({level})",
            "supported_levels": supported,
        }
    return {
        "arch": arch,
        "isa_level": arch,
        "features": sorted(tokens),
        "detail": f"illumos isainfo ({arch})",
        "supported_levels": [arch] if arch != "unknown" else [],
    }


def _run_text(cmd: list[str], timeout: int = 3) -> str:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
        return (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
    except (OSError, subprocess.SubprocessError):
        return ""


def _detect_windows_isa(arch: str) -> dict[str, Any]:
    """Best-effort native ISA detection on Windows using stdlib ctypes/platform."""
    features: set[str] = set()
    detail = platform.processor() or "Windows CPU"
    if arch == "x86_64":
        try:
            import ctypes

            is_feat = ctypes.windll.kernel32.IsProcessorFeaturePresent  # type: ignore[attr-defined]
            if is_feat(13):
                features.update({"sse3", "ssse3", "sse4_1", "sse4_2", "popcnt", "lahf_lm"})
            if is_feat(14):
                features.add("cx16")
            if is_feat(39):
                features.update({"avx", "xsave"})
            if is_feat(40):
                features.update({"avx2", "bmi1", "bmi2", "f16c", "fma", "lzcnt", "movbe"})
            if is_feat(41):
                features.update({"avx512f", "avx512bw", "avx512cd", "avx512dq", "avx512vl"})
        except (AttributeError, OSError):
            pass
        level, supported = compute_x86_64_isa_level(features)
        return {
            "arch": "x86_64",
            "isa_level": level,
            "features": sorted(features),
            "detail": detail,
            "supported_levels": supported,
        }
    return {
        "arch": arch,
        "isa_level": arch,
        "features": sorted(features),
        "detail": detail,
        "supported_levels": [arch] if arch != "unknown" else [],
    }


def detect_cpu_isa() -> dict[str, Any]:
    """Detect host CPU architecture and ISA level natively across Unix/BSD/illumos/Windows."""
    plat = sys.platform.lower()
    raw_arch = platform.machine()
    arch = _normalize_arch(raw_arch)
    os_name = plat

    if plat.startswith("linux"):
        os_name = "linux"
        cpuinfo = Path("/proc/cpuinfo")
        if cpuinfo.is_file():
            try:
                parsed = parse_proc_cpuinfo(cpuinfo.read_text(encoding="utf-8", errors="replace"), arch_hint=arch)
                return {**parsed, "os": os_name}
            except OSError:
                pass
    elif plat.startswith("freebsd"):
        os_name = "freebsd"
        chunks = [
            _run_text(["sysctl", "hw.model"]),
            _run_text(["sysctl", "machdep.cpu.features", "machdep.cpu.extfeatures", "machdep.cpu.leaf7_features"]),
            _run_text(["dmesg"]),
        ]
        parsed = parse_sysctl_output("\n".join(chunks), os_name=os_name, arch_hint=arch)
        return {**parsed, "os": os_name}
    elif plat.startswith("openbsd"):
        os_name = "openbsd"
        chunks = [_run_text(["sysctl", "hw.model"]), _run_text(["dmesg"])]
        parsed = parse_sysctl_output("\n".join(chunks), os_name=os_name, arch_hint=arch)
        return {**parsed, "os": os_name}
    elif plat.startswith("netbsd"):
        os_name = "netbsd"
        chunks = [_run_text(["sysctl", "hw.model", "machdep.cpu_brand"]), _run_text(["cpuctl", "identify", "0"])]
        parsed = parse_sysctl_output("\n".join(chunks), os_name=os_name, arch_hint=arch)
        return {**parsed, "os": os_name}
    elif plat.startswith("sunos") or plat.startswith("illumos"):
        os_name = "illumos"
        parsed = parse_isainfo_output(_run_text(["isainfo", "-v"]), arch_hint=arch)
        return {**parsed, "os": os_name}
    elif plat.startswith("win32"):
        os_name = "windows"
        parsed = _detect_windows_isa(arch)
        return {**parsed, "os": os_name}

    default_level = arch if arch in ("arm64", "riscv64") else "x86-64-v1"
    return {
        "arch": arch,
        "isa_level": default_level,
        "features": [],
        "os": os_name,
        "detail": platform.processor() or raw_arch or "unknown",
        "supported_levels": [default_level] if default_level != "unknown" else [],
    }


def is_isa_compatible(host_isa: str, min_isa: str) -> tuple[bool, str]:
    """Compare host ISA level against required minimum ISA level."""
    req = normalize_isa_level(min_isa)
    if not req or req == "any":
        return True, "No minimum ISA requirement."

    host = normalize_isa_level(host_isa)
    if not host:
        return False, f"Unknown host ISA; requires {req}."

    if req in X86_64_LEVEL_ORDER:
        if host not in X86_64_LEVEL_ORDER:
            return False, f"Cross-architecture mismatch: host is {host}, target requires {req}."
        if X86_64_LEVEL_ORDER.index(host) >= X86_64_LEVEL_ORDER.index(req):
            return True, f"Host {host} satisfies {req}."
        return False, f"Host {host} is below required {req}."

    if req in RISCV64_LEVEL_ORDER:
        if host not in RISCV64_LEVEL_ORDER:
            return False, f"Cross-architecture mismatch: host is {host}, target requires {req}."
        if RISCV64_LEVEL_ORDER.index(host) >= RISCV64_LEVEL_ORDER.index(req):
            return True, f"Host {host} satisfies {req}."
        return False, f"Host {host} is below required {req}."

    if req in ARM64_LEVEL_ORDER:
        if host == "arm64":
            if req == "armv8.0-a":
                return True, f"Host arm64 satisfies {req}."
            return False, f"Host arm64 tier unknown; requires {req}."
        if host not in ARM64_LEVEL_ORDER:
            return False, f"Cross-architecture mismatch: host is {host}, target requires {req}."
        if ARM64_LEVEL_ORDER.index(host) >= ARM64_LEVEL_ORDER.index(req):
            return True, f"Host {host} satisfies {req}."
        return False, f"Host {host} is below required {req}."

    if req == "arm64":
        if host == "arm64" or host in ARM64_LEVEL_ORDER:
            return True, "Host arm64 satisfies arm64."
        return False, f"Cross-architecture mismatch: host is {host}, target requires arm64."

    if host == req:
        return True, f"Host {host} matches {req}."
    return False, f"Host {host} does not satisfy {req}."
