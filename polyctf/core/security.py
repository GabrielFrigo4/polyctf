"""Security validation primitives and isolation guards for PolyCTF."""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urlparse

IDENTIFIER_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
RESERVED_WINDOWS_NAMES = frozenset(
    {
        "con",
        "prn",
        "aux",
        "nul",
        *(f"com{i}" for i in range(1, 10)),
        *(f"lpt{i}" for i in range(1, 10)),
    }
)
ALLOWED_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost"})


class PolyCTFSecurityError(ValueError):
    """Raised when an input violates PolyCTF security or isolation invariants."""


def validate_identifier(value: object, field_name: str = "identifier") -> str:
    """Validate a safe lowercase identifier with no traversal or delimiter chars."""
    if not isinstance(value, str):
        raise PolyCTFSecurityError(f"{field_name} must be a string")
    if not IDENTIFIER_RE.fullmatch(value):
        raise PolyCTFSecurityError(f"Invalid {field_name}: {value!r}")
    if value in RESERVED_WINDOWS_NAMES:
        raise PolyCTFSecurityError(f"Reserved {field_name}: {value!r}")
    return value


def validate_level(value: object) -> int:
    """Validate a positive integer CTF level, rejecting booleans."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise PolyCTFSecurityError(f"Invalid level type: {type(value).__name__}")
    if value < 1 or value > 99:
        raise PolyCTFSecurityError(f"Level out of range (1..99): {value}")
    return value


def validate_port(value: object, field_name: str = "port") -> int:
    """Validate a TCP port number in the inclusive range 1..65535."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise PolyCTFSecurityError(f"Invalid {field_name} type: {type(value).__name__}")
    if value < 1 or value > 65535:
        raise PolyCTFSecurityError(f"{field_name} out of range (1..65535): {value}")
    return value


def ensure_loopback_host(host: object) -> str:
    """Enforce strict loopback-only host binding (rejecting 0.0.0.0 and ::)."""
    if not isinstance(host, str) or host not in ALLOWED_LOOPBACK_HOSTS:
        raise PolyCTFSecurityError(
            f"Refusing non-loopback bind host {host!r}; only 127.0.0.1 is permitted"
        )
    return "127.0.0.1"


def ensure_within(base_dir: Path, target: Path) -> Path:
    """Resolve target and verify it stays strictly within base_dir."""
    resolved_base = base_dir.resolve()
    resolved_target = (resolved_base / target).resolve() if not target.is_absolute() else target.resolve()
    if not resolved_target.is_relative_to(resolved_base):
        raise PolyCTFSecurityError(f"Path traversal blocked: {target}")
    return resolved_target


def validate_https_url(url: object) -> str:
    """Require a well-formed HTTPS URL with a non-empty hostname."""
    if not isinstance(url, str) or not url.strip():
        raise PolyCTFSecurityError("URL must be a non-empty string")
    parsed = urlparse(url.strip())
    if parsed.scheme != "https" or not parsed.netloc:
        raise PolyCTFSecurityError(f"Only HTTPS URLs are permitted: {url!r}")
    return url.strip()


def validate_git_source(source: object) -> tuple[str, str]:
    """Validate a Track Pack source as a safe remote Git URL or local directory.

    Returns a tuple of (kind, normalized_source) where kind is 'local' or 'git'.
    """
    if not isinstance(source, str) or not source.strip():
        raise PolyCTFSecurityError("Track source must be a non-empty string")
    raw = source.strip()
    if raw.startswith("-"):
        raise PolyCTFSecurityError(f"Git option injection blocked: {raw!r}")
    local_candidate = Path(raw)
    if local_candidate.exists():
        if not local_candidate.is_dir():
            raise PolyCTFSecurityError(f"Local track source must be a directory: {raw!r}")
        return ("local", str(local_candidate.resolve()))
    lowered = raw.lower()
    if lowered.startswith(("file://", "ext::", "git://", "http://")):
        raise PolyCTFSecurityError(f"Forbidden Git transport protocol: {raw!r}")
    if raw.startswith("git@") and ":" in raw:
        return ("git", raw)
    parsed = urlparse(raw)
    if parsed.scheme in ("https", "ssh") and parsed.netloc:
        return ("git", raw)
    raise PolyCTFSecurityError(f"Unsupported track source: {raw!r}")
