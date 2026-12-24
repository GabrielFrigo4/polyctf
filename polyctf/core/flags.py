"""Dynamic HMAC-SHA256 flag derivation and constant-time verification."""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import tempfile
from pathlib import Path

from polyctf.core.security import PolyCTFSecurityError, validate_identifier, validate_level

FLAG_PREFIX = "POLYCTF{"
FLAG_SUFFIX = "}"
SECRET_FILENAME = "secret.key"
SECRET_BYTES = 32


def load_or_create_secret(data_dir: Path) -> bytes:
    """Load the per-installation 32-byte secret key or create it atomically with mode 0600."""
    data_dir.mkdir(parents=True, exist_ok=True)
    secret_path = data_dir / SECRET_FILENAME
    if secret_path.exists():
        raw = secret_path.read_bytes()
        if len(raw) < SECRET_BYTES:
            raise PolyCTFSecurityError(
                f"Corrupted secret key at {secret_path}: expected >= {SECRET_BYTES} bytes, got {len(raw)}"
            )
        return raw[:SECRET_BYTES]
    secret = secrets.token_bytes(SECRET_BYTES)
    fd, tmp_name = tempfile.mkstemp(prefix=".secret-", suffix=".tmp", dir=data_dir)
    tmp_path = Path(tmp_name)
    try:
        try:
            with os.fdopen(fd, "wb") as fp:
                fp.write(secret)
                fp.flush()
                os.fsync(fp.fileno())
        except Exception:
            if tmp_path.exists():
                tmp_path.unlink()
            raise
        try:
            os.chmod(tmp_path, 0o600)
        except OSError:
            pass
        os.replace(tmp_path, secret_path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink()
    try:
        os.chmod(secret_path, 0o600)
    except OSError:
        pass
    return secret


def normalize_flag_prefix(prefix: str | None) -> str:
    """Normalize a diegetic flag prefix (defaults to 'POLYCTF')."""
    raw = (prefix or "POLYCTF").strip().strip("{}").upper()
    if not raw or not all(ch.isalnum() or ch in "_-" for ch in raw):
        raise PolyCTFSecurityError(f"Invalid flag prefix: {prefix!r}")
    return raw


def derive_flag(
    track_id: str,
    os_id: str,
    level: int,
    secret: bytes,
    prefix: str | None = None,
) -> str:
    """Derive a deterministic per-installation flag using HMAC-SHA256."""
    clean_track = validate_identifier(track_id, "track_id")
    clean_os = validate_identifier(os_id, "os_id")
    clean_level = validate_level(level)
    if not isinstance(secret, (bytes, bytearray)) or len(secret) < 16:
        raise ValueError("Secret key must be at least 16 bytes")
    tag = normalize_flag_prefix(prefix)
    message = f"{clean_track}:{clean_os}:{clean_level}".encode("utf-8")
    digest = hmac.new(bytes(secret), message, hashlib.sha256).hexdigest()[:32]
    return f"{tag}{{{digest}}}"


def verify_flag(
    submitted: str,
    track_id: str,
    os_id: str,
    level: int,
    secret: bytes,
    prefix: str | None = None,
) -> bool:
    """Verify a submitted flag against the derived value in constant time."""
    if not isinstance(submitted, str) or len(submitted) > 256:
        return False
    expected = derive_flag(track_id, os_id, level, secret, prefix=prefix)
    return hmac.compare_digest(expected.encode("utf-8"), submitted.strip().encode("utf-8"))


def generate_track_flags(
    track_id: str,
    os_id: str,
    levels: list[int],
    secret: bytes,
    prefix: str | None = None,
) -> dict[int, str]:
    """Generate a mapping of level number to dynamic flag for a track and OS."""
    return {
        validate_level(lvl): derive_flag(track_id, os_id, lvl, secret, prefix=prefix)
        for lvl in levels
    }
