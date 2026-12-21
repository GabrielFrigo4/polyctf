"""Tests for multi-section track discovery, integrity, comparison, and writeups."""

from __future__ import annotations

import unittest

from polyctf.core.catalog import SECTIONS, normalize_os_id
from polyctf.core.tracks import compare_track_oses, discover_tracks, read_track_writeup


class TestSectionsAndTracks(unittest.TestCase):
    """Validate all discovered tracks across containers, vms, specialized, and binexp."""

    def test_catalog_declares_four_canonical_sections(self) -> None:
        """Canonical section order matches the four PolyCTF tracks categories."""
        self.assertEqual(SECTIONS, ("containers", "vms", "specialized", "binexp"))

    def test_discovered_tracks_integrity_and_no_collisions(self) -> None:
        """Every discovered track has valid IDs, levels, comparison matrix, and writeup."""
        tracks = discover_tracks()
        self.assertGreaterEqual(len(tracks), 1)
        seen_ids: set[str] = set()
        for track_id, track in sorted(tracks.items()):
            with self.subTest(track_id=track_id):
                self.assertEqual(track_id, track.track_id)
                self.assertNotIn(track_id, seen_ids)
                seen_ids.add(track_id)
                self.assertIn(track.section, SECTIONS)
                self.assertGreaterEqual(len(track.levels), 1)
                self.assertEqual(normalize_os_id("debian64"), "debian")
                comparison = compare_track_oses(track)
                self.assertEqual(comparison["track_id"], track.track_id)
                self.assertIn("os_ids", comparison)
                writeup = read_track_writeup(track)
                self.assertIsInstance(writeup, str)


if __name__ == "__main__":
    unittest.main()
