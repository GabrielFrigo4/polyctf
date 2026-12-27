"""Wave v9 regression tests for UI polish, unique covers, expanded content, and Almanac/Academy."""

from __future__ import annotations

import hashlib
import pathlib
import tomllib
import unittest

from polyctf.web.server import STATIC_FILES


ROOT = pathlib.Path(__file__).resolve().parents[1]


class TestWaveV9Invariants(unittest.TestCase):
    """Locks Wave v9 content, UX, and Almanac/Academy invariants."""

    def test_glossary_articles_registered_and_no_ui_dry_run(self) -> None:
        self.assertIn("glossary_articles.js", STATIC_FILES)
        idx = (ROOT / "polyctf" / "web" / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn('src="/glossary_articles.js"', idx)
        self.assertNotIn("ab-dry-run", idx)
        ops = (ROOT / "polyctf" / "web" / "static" / "ui_ops.js").read_text(encoding="utf-8")
        self.assertNotIn("dry-run-toggle", ops)

    def test_all_31_tracks_unique_covers_standardized_titles_and_rich_docs(self) -> None:
        track_dirs = sorted(p for p in (ROOT / "tracks").iterdir() if p.is_dir() and (p / "track.toml").is_file())
        self.assertGreaterEqual(len(track_dirs), 31)
        hashes = set()
        for td in track_dirs:
            meta = tomllib.loads((td / "track.toml").read_text(encoding="utf-8")).get("track", {})
            codename = str(meta.get("codename", ""))
            self.assertIn(":", codename, f"Missing NOME: SOBRENOME in {td.name}: {codename}")
            cover = td / "cover.svg"
            self.assertTrue(cover.is_file(), f"Missing cover.svg in {td.name}")
            hashes.add(hashlib.sha256(cover.read_bytes()).hexdigest())
            self.assertGreaterEqual((td / "dossier.md").stat().st_size, 2500, f"Short dossier in {td.name}")
            self.assertGreaterEqual((td / "almanac.md").stat().st_size, 3000, f"Short almanac in {td.name}")
        self.assertEqual(len(hashes), len(track_dirs))

    def test_all_29_academy_articles_expanded(self) -> None:
        articles = sorted((ROOT / "polyctf" / "web" / "articles").glob("*.md"))
        self.assertEqual(len(articles), 29)
        for art in articles:
            lines = len(art.read_text(encoding="utf-8").splitlines())
            self.assertGreaterEqual(lines, 80, f"Short academy article {art.name}: {lines} lines")


if __name__ == "__main__":
    unittest.main()
