"""Security validation primitives and isolation guards for PolyCTF."""

from __future__ import annotations

import re
import stat
import tarfile
import zipfile
from pathlib import Path
from urllib.parse import urlparse

IDENTIFIER_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
SAFE_FILENAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
HEX_DIGEST_RE = re.compile(r"^[0-9a-f]+$")
GIT_SCP_RE = re.compile(r"^git@[A-Za-z0-9.-]+:[A-Za-z0-9._/~-]+$")
CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")
FORBIDDEN_GIT_TOKENS = ("--upload-pack", "--receive-pack", "--exec", ";", "$(", "`")
SUPPORTED_HASH_ALGOS: dict[str, int] = {"sha256": 64, "sha512": 128}
RESERVED_WINDOWS_NAMES = frozenset(
    {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}
)
ALLOWED_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost"})
MAX_UNIX_SOCKET_BYTES = 100
DEFAULT_EXTRACT_MAX_BYTES = 512 * 1024 * 1024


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


def validate_hex_digest(digest: object, algo: str) -> str:
    """Validate a lowercase hexadecimal SHA-256 or SHA-512 digest."""
    algo_norm = algo.lower() if isinstance(algo, str) else ""
    expected_len = SUPPORTED_HASH_ALGOS.get(algo_norm)
    if expected_len is None:
        raise PolyCTFSecurityError(f"Unsupported hash algorithm: {algo!r}")
    if not isinstance(digest, str):
        raise PolyCTFSecurityError("Digest must be a string")
    raw = digest.strip().lower()
    if len(raw) != expected_len or not HEX_DIGEST_RE.fullmatch(raw):
        raise PolyCTFSecurityError(f"Invalid {algo_norm} hex digest")
    return raw


def validate_safe_filename(name: object) -> str:
    """Validate a single safe filename without path separators or traversal."""
    if not isinstance(name, str) or not SAFE_FILENAME_RE.fullmatch(name):
        raise PolyCTFSecurityError(f"Invalid filename: {name!r}")
    if ".." in name:
        raise PolyCTFSecurityError(f"Path traversal in filename: {name!r}")
    if name.split(".", 1)[0].lower() in RESERVED_WINDOWS_NAMES:
        raise PolyCTFSecurityError(f"Reserved filename: {name!r}")
    return name


def escape_qemu_opt(value: object) -> str:
    """Reject control characters and commas to prevent QEMU option injection."""
    if not isinstance(value, str) or not value:
        raise PolyCTFSecurityError("QEMU option value must be a non-empty string")
    if CONTROL_CHARS_RE.search(value) or "," in value:
        raise PolyCTFSecurityError(f"Unsafe QEMU option value rejected: {value!r}")
    return value


def validate_unix_socket_path(path: Path) -> Path:
    """Ensure a Unix domain socket path fits within POSIX sun_path limits."""
    raw = escape_qemu_opt(str(path))
    if len(raw.encode("utf-8")) >= MAX_UNIX_SOCKET_BYTES:
        raise PolyCTFSecurityError(f"Unix socket path exceeds {MAX_UNIX_SOCKET_BYTES - 1} bytes: {raw!r}")
    return path


def validate_https_url(
    url: object,
    allowed_hosts: frozenset[str] | set[str] | None = None,
) -> str:
    """Require an HTTPS URL with no userinfo, control chars, or disallowed host."""
    if not isinstance(url, str) or not url.strip():
        raise PolyCTFSecurityError("URL must be a non-empty string")
    raw = url.strip()
    if CONTROL_CHARS_RE.search(raw) or any(ch.isspace() for ch in raw):
        raise PolyCTFSecurityError(f"Invalid characters in URL: {raw!r}")
    parsed = urlparse(raw)
    if parsed.scheme != "https" or not parsed.netloc or not parsed.hostname:
        raise PolyCTFSecurityError(f"Only HTTPS URLs are permitted: {raw!r}")
    if parsed.username is not None or parsed.password is not None:
        raise PolyCTFSecurityError(f"URL userinfo is forbidden: {raw!r}")
    if allowed_hosts is not None:
        normalized_hosts = {host.lower() for host in allowed_hosts}
        if parsed.hostname.lower() not in normalized_hosts:
            raise PolyCTFSecurityError(f"Disallowed URL host {parsed.hostname!r}: {raw!r}")
    return raw


def validate_git_source(source: object) -> tuple[str, str]:
    """Validate a Track Pack source as a safe remote Git URL or local directory."""
    if not isinstance(source, str) or not source.strip():
        raise PolyCTFSecurityError("Track source must be a non-empty string")
    if CONTROL_CHARS_RE.search(source):
        raise PolyCTFSecurityError(f"Control characters blocked in track source: {source!r}")
    raw = source.strip()
    if raw.startswith("-"):
        raise PolyCTFSecurityError(f"Git option injection blocked: {raw!r}")
    local_candidate = Path(raw)
    if local_candidate.exists():
        if not local_candidate.is_dir():
            raise PolyCTFSecurityError(f"Local track source must be a directory: {raw!r}")
        return ("local", str(local_candidate.resolve()))
    lowered = raw.lower()
    if lowered.startswith(("file://", "ext::", "git://", "http://", "fd::", "ftp://")):
        raise PolyCTFSecurityError(f"Forbidden Git transport protocol: {raw!r}")
    if any(ch.isspace() for ch in raw) or any(tok in lowered for tok in FORBIDDEN_GIT_TOKENS):
        raise PolyCTFSecurityError(f"Unsafe Git source rejected: {raw!r}")
    if raw.startswith("git@"):
        if not GIT_SCP_RE.fullmatch(raw) or ".." in raw.split(":", 1)[1]:
            raise PolyCTFSecurityError(f"Invalid SCP-style Git source: {raw!r}")
        return ("git", raw)
    parsed = urlparse(raw)
    if parsed.scheme in ("https", "ssh") and parsed.netloc and parsed.hostname:
        if parsed.password is not None:
            raise PolyCTFSecurityError(f"Password in Git URL is forbidden: {raw!r}")
        return ("git", raw)
    raise PolyCTFSecurityError(f"Unsupported track source: {raw!r}")


def _validate_archive_member_path(name: str, dest_dir: Path) -> Path:
    """Validate that an archive entry path stays strictly inside dest_dir."""
    if not name or CONTROL_CHARS_RE.search(name):
        raise PolyCTFSecurityError(f"Unsafe archive member name: {name!r}")
    normalized = name.replace("\\", "/")
    if normalized.startswith("/") or (len(normalized) >= 2 and normalized[1] == ":"):
        raise PolyCTFSecurityError(f"Absolute archive member blocked: {name!r}")
    parts = Path(normalized).parts
    if any(part == ".." for part in parts):
        raise PolyCTFSecurityError(f"Archive path traversal blocked: {name!r}")
    return ensure_within(dest_dir, Path(normalized))


def _stream_copy_bounded(src: object, dest: Path, max_remaining: int) -> int:
    """Copy bytes from a binary stream to dest while enforcing a byte ceiling."""
    written = 0
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("wb") as out:
        while True:
            chunk = src.read(65536)
            if not chunk:
                break
            written += len(chunk)
            if written > max_remaining:
                raise PolyCTFSecurityError("Archive extraction exceeded max_bytes limit")
            out.write(chunk)
    return written


def safe_extract_tar(
    archive_path: Path,
    dest_dir: Path,
    max_bytes: int = DEFAULT_EXTRACT_MAX_BYTES,
) -> list[Path]:
    """Safely extract a tar archive blocking traversal, links, devices, and bombs."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []
    total_bytes = 0
    with tarfile.open(archive_path, "r:*") as tf:
        members = tf.getmembers()
        for member in members:
            target = _validate_archive_member_path(member.name, dest_dir)
            if member.issym() or member.islnk() or member.isdev() or member.isfifo():
                raise PolyCTFSecurityError(f"Forbidden tar entry type: {member.name!r}")
            if not (member.isdir() or member.isfile()):
                raise PolyCTFSecurityError(f"Unsupported tar entry type: {member.name!r}")
            if member.size < 0 or total_bytes + member.size > max_bytes:
                raise PolyCTFSecurityError("Tar archive exceeded max_bytes limit")
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            src = tf.extractfile(member)
            if src is None:
                continue
            with src:
                total_bytes += _stream_copy_bounded(src, target, max_bytes - total_bytes)
            extracted.append(target)
    return extracted


def safe_extract_zip(
    archive_path: Path,
    dest_dir: Path,
    max_bytes: int = DEFAULT_EXTRACT_MAX_BYTES,
) -> list[Path]:
    """Safely extract a zip archive blocking traversal, symlinks, and zip bombs."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []
    total_bytes = 0
    with zipfile.ZipFile(archive_path, "r") as zf:
        for info in zf.infolist():
            mode = info.external_attr >> 16
            if stat.S_ISLNK(mode):
                raise PolyCTFSecurityError(f"Zip symlink entry blocked: {info.filename!r}")
            target = _validate_archive_member_path(info.filename, dest_dir)
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            if info.file_size < 0 or total_bytes + info.file_size > max_bytes:
                raise PolyCTFSecurityError("Zip archive exceeded max_bytes limit")
            with zf.open(info, "r") as src:
                total_bytes += _stream_copy_bounded(src, target, max_bytes - total_bytes)
            extracted.append(target)
    return extracted
