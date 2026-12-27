"""Integrity tests for PolyCTF SVG assets (track covers and OS icons)."""

from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

REPO_ROOT = Path(__file__).resolve().parent.parent
COVERS_DIR = REPO_ROOT / "tracks"
OS_ICONS_DIR = REPO_ROOT / "polyctf" / "web" / "static" / "os_icons"

EXPECTED_OS_ICONS = {
    "almalinux.svg", "fedora.svg", "gentoo.svg", "void.svg", "chimera.svg",
    "alpine.svg",
    "amazonlinux.svg",
    "arch.svg",
    "artix.svg",
    "azurelinux.svg",
    "debian.svg",
    "devuan.svg",
    "flatcar.svg",
    "freebsd.svg",
    "kali.svg",
    "netbsd.svg",
    "omnios.svg",
    "openbsd.svg",
    "oraclelinux.svg",
    "rocky.svg",
    "talos.svg",
    "ubuntu.svg",
    "windows.svg",
    "linux.svg",
    "illumos.svg",
    "smartos.svg",
    "openindiana.svg",
    "macos.svg",
    "dragonfly.svg",
    "nixos.svg",
    "opensuse.svg",
    "qubes.svg",
    "slackware.svg",
}


class TestAssetsIntegrity(unittest.TestCase):
    def test_track_covers_xml_and_reduced_motion(self) -> None:
        covers = sorted(COVERS_DIR.glob("*/cover.svg"))
        self.assertGreaterEqual(len(covers), 31, f"Expected >= 31 cover.svg files, found {len(covers)}")
        for path in covers:
            text = path.read_text(encoding="utf-8")
            with self.subTest(cover=str(path.relative_to(REPO_ROOT))):
                root = ET.fromstring(text)
                self.assertEqual(root.tag.split("}")[-1], "svg")
                has_anim = ("@keyframes" in text) or ("animation:" in text)
                if has_anim:
                    self.assertIn(
                        "prefers-reduced-motion",
                        text,
                        f"{path} has animations without prefers-reduced-motion media query",
                    )

    def test_os_icons_xml_and_sanitization(self) -> None:
        icons = sorted(OS_ICONS_DIR.glob("*.svg"))
        found_names = {p.name for p in icons}
        self.assertEqual(found_names, EXPECTED_OS_ICONS)
        for path in icons:
            text = path.read_text(encoding="utf-8")
            with self.subTest(icon=path.name):
                root = ET.fromstring(text)
                self.assertEqual(root.tag.split("}")[-1], "svg")
                self.assertIn("viewBox", root.attrib, f"{path.name} missing viewBox")
                self.assertEqual(
                    root.attrib.get("preserveAspectRatio"),
                    "xMidYMid meet",
                    f"{path.name} missing preserveAspectRatio='xMidYMid meet'",
                )
                self.assertIsNone(
                    re.search(r"<script\b", text, re.IGNORECASE),
                    f"{path.name} contains <script>",
                )
                self.assertIsNone(
                    re.search(r"\son[a-z]+\s*=", text, re.IGNORECASE),
                    f"{path.name} contains inline event handler",
                )
                self.assertIsNone(
                    re.search(r"<image\b[^>]*https?://", text, re.IGNORECASE),
                    f"{path.name} contains external <image> ref",
                )
                for el in root.iter():
                    local = el.tag.split("}")[-1].lower()
                    self.assertNotIn(local, ("script", "foreignobject", "image"))

    def test_os_icons_notice_exists_and_lists_all(self) -> None:
        notice_path = OS_ICONS_DIR / "NOTICE.txt"
        self.assertTrue(notice_path.is_file(), "NOTICE.txt is missing")
        notice_text = notice_path.read_text(encoding="utf-8")
        for icon_name in sorted(EXPECTED_OS_ICONS):
            self.assertIn(icon_name, notice_text, f"{icon_name} missing from NOTICE.txt")


if __name__ == "__main__":
    unittest.main()
