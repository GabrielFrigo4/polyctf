"""Tests for safe_extract_tar and safe_extract_zip against traversal and symlink attacks."""

from __future__ import annotations

import io
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

from polyctf.core.security import PolyCTFSecurityError, safe_extract_tar, safe_extract_zip


class TestArchiveSafety(unittest.TestCase):
    """Verify tar-slip, zip-slip, symlink, and max_bytes defenses."""

    def test_safe_extract_tar_allows_clean_and_blocks_attacks(self) -> None:
        """safe_extract_tar extracts valid files and rejects ../, /etc, and symlinks."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good_tar = root / "good.tar"
            with tarfile.open(good_tar, "w") as tf:
                payload = b"hello"
                info = tarfile.TarInfo("sub/ok.txt")
                info.size = len(payload)
                tf.addfile(info, io.BytesIO(payload))
            out_good = root / "out_good"
            extracted = safe_extract_tar(good_tar, out_good)
            self.assertEqual(len(extracted), 1)
            self.assertEqual((out_good / "sub" / "ok.txt").read_bytes(), b"hello")

            for bad_name in ("../escape.txt", "/etc/passwd"):
                bad_tar = root / "bad.tar"
                with tarfile.open(bad_tar, "w") as tf:
                    data = b"pwn"
                    info = tarfile.TarInfo(bad_name)
                    info.size = len(data)
                    tf.addfile(info, io.BytesIO(data))
                with self.assertRaises(PolyCTFSecurityError):
                    safe_extract_tar(bad_tar, root / "out_bad")

            sym_tar = root / "sym.tar"
            with tarfile.open(sym_tar, "w") as tf:
                info = tarfile.TarInfo("link")
                info.type = tarfile.SYMTYPE
                info.linkname = "/etc/passwd"
                tf.addfile(info)
            with self.assertRaises(PolyCTFSecurityError):
                safe_extract_tar(sym_tar, root / "out_sym")

    def test_safe_extract_zip_allows_clean_and_blocks_attacks(self) -> None:
        """safe_extract_zip extracts valid files and rejects ../, /etc, symlinks, and bombs."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            good_zip = root / "good.zip"
            with zipfile.ZipFile(good_zip, "w") as zf:
                zf.writestr("sub/ok.txt", b"world")
            out_good = root / "out_good"
            extracted = safe_extract_zip(good_zip, out_good)
            self.assertEqual(len(extracted), 1)
            self.assertEqual((out_good / "sub" / "ok.txt").read_bytes(), b"world")

            for bad_name in ("../escape.txt", "/etc/passwd"):
                bad_zip = root / "bad.zip"
                with zipfile.ZipFile(bad_zip, "w") as zf:
                    zf.writestr(bad_name, b"pwn")
                with self.assertRaises(PolyCTFSecurityError):
                    safe_extract_zip(bad_zip, root / "out_bad")

            sym_zip = root / "sym.zip"
            with zipfile.ZipFile(sym_zip, "w") as zf:
                info = zipfile.ZipInfo("link")
                info.external_attr = 0o120777 << 16
                zf.writestr(info, "/etc/passwd")
            with self.assertRaises(PolyCTFSecurityError):
                safe_extract_zip(sym_zip, root / "out_sym")

            bomb_zip = root / "bomb.zip"
            with zipfile.ZipFile(bomb_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("big.bin", b"0" * 4096)
            with self.assertRaises(PolyCTFSecurityError):
                safe_extract_zip(bomb_zip, root / "out_bomb", max_bytes=1024)


if __name__ == "__main__":
    unittest.main()
