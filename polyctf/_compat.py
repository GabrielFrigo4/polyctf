"""IFUNC-style runtime capability helpers for PolyCTF (Python 3.11+ floor)."""

from __future__ import annotations

import os
import shutil
import sys
import tarfile
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from types import MappingProxyType
from typing import Any, TypeVar

_K = TypeVar("_K")
_V = TypeVar("_V")

MIN_PYTHON: tuple[int, int] = (3, 11)
HAS_PATH_COPY: bool = callable(getattr(Path, "copy", None))
HAS_PATH_WALK: bool = callable(getattr(Path, "walk", None))
HAS_TAR_DATA_FILTER: bool = callable(getattr(tarfile, "data_filter", None))


def copy_file(src: str | os.PathLike[str], dst: str | os.PathLike[str]) -> Path:
    """Copy a file using ``Path.copy`` when available, falling back to ``shutil.copyfile``.

    Args:
        src: Source file path.
        dst: Destination file path.

    Returns:
        Destination ``Path`` object.
    """
    src_path = Path(src)
    dst_path = Path(dst)
    path_copy = getattr(src_path, "copy", None)
    if callable(path_copy):
        return Path(path_copy(dst_path))
    return Path(shutil.copyfile(src_path, dst_path))


def safe_tar_filter(tar_mod: Any = tarfile) -> Callable[..., Any] | None:
    """Return the stdlib ``tarfile.data_filter`` callable when supported at runtime.

    Args:
        tar_mod: Module exposing optional ``data_filter`` attribute.

    Returns:
        The filter callable when available, otherwise ``None``.
    """
    data_filter = getattr(tar_mod, "data_filter", None)
    return data_filter if callable(data_filter) else None


def walk_dir(root: str | os.PathLike[str]) -> Iterator[tuple[Path, list[str], list[str]]]:
    """Yield ``(dirpath, dirnames, filenames)`` via ``Path.walk`` or ``os.walk``.

    Args:
        root: Base directory path to traverse.

    Returns:
        Iterator yielding ``(Path, list[str], list[str])`` tuples.
    """
    root_path = Path(root)
    walker = getattr(root_path, "walk", None)
    if callable(walker):
        for dirpath, dirnames, filenames in walker():
            yield Path(dirpath), list(dirnames), list(filenames)
        return
    for dirpath_str, dirnames, filenames in os.walk(root_path):
        yield Path(dirpath_str), list(dirnames), list(filenames)


def frozen_mapping(data: Mapping[_K, _V]) -> Mapping[_K, _V]:
    """Return a read-only ``MappingProxyType`` copy of ``data``.

    Args:
        data: Mapping to snapshot as immutable.

    Returns:
        Immutable mapping view.
    """
    return MappingProxyType(dict(data))


def configure_utf8_stdio() -> None:
    """Reconfigure standard streams to UTF-8 with LF newlines on output streams."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if not callable(reconfigure):
            continue
        try:
            if stream is sys.stdin:
                reconfigure(encoding="utf-8", errors="replace")
            else:
                reconfigure(encoding="utf-8", errors="replace", newline="\n")
        except (OSError, ValueError):
            pass


__all__ = [
    "HAS_PATH_COPY",
    "HAS_PATH_WALK",
    "HAS_TAR_DATA_FILTER",
    "MIN_PYTHON",
    "configure_utf8_stdio",
    "copy_file",
    "frozen_mapping",
    "safe_tar_filter",
    "walk_dir",
]
