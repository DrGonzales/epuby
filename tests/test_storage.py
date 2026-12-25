"""Tests für gemeinsame Ablage-Helfer (Reader-Key, Cover-Pfad, Unique-Path)."""

from __future__ import annotations

import os
import re
import tempfile
import unittest
from pathlib import Path

from epuby.core.storage import cover_rel_path, reader_cache_key, unique_path


class ReaderCacheKeyTest(unittest.TestCase):
    def test_overrides_and_sanitizing(self):
        path = Path("/nicht/vorhanden/Mein Buch & Co.epub")
        key = reader_cache_key(path, size=123, mtime=456.9)
        expected = re.sub(r"\W+", "_", path.stem)[:60] + "_123_456"
        self.assertEqual(key, expected)
        self.assertTrue(key.startswith("Mein_Buch_Co_123"))

    def test_default_uses_file_stat(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Buch.epub"
            path.write_bytes(b"abc")
            st = path.stat()
            self.assertEqual(
                reader_cache_key(path),
                f"Buch_{st.st_size}_{int(st.st_mtime)}",
            )
            self.assertEqual(
                reader_cache_key(path, mtime=10),
                f"Buch_{st.st_size}_10",
            )

    def test_long_stem_is_truncated_after_sanitizing(self):
        stem = "Ein sehr langer Buchtitel mit vielen Wörtern " * 4
        key = reader_cache_key(Path(f"/tmp/{stem}.epub"), size=7, mtime=1)
        prefix, size, mtime = key.rsplit("_", 2)
        self.assertLessEqual(len(prefix), 60)
        self.assertEqual((size, mtime), ("7", "1"))
        self.assertNotIn(" ", prefix)


class CoverPathTest(unittest.TestCase):
    def test_uses_hash_prefix_and_extension(self):
        file_hash = "abcdef0123456789" + "f" * 48
        self.assertEqual(cover_rel_path(file_hash, ".jpg"), "covers/abcdef0123456789.jpg")
        self.assertEqual(cover_rel_path("kurz", ".png"), "covers/kurz.png")


class UniquePathTest(unittest.TestCase):
    def test_numbers_collisions_without_overwriting(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "Titel.epub"
            self.assertEqual(unique_path(target), target)
            target.write_bytes(b"1")
            second = unique_path(target)
            self.assertEqual(second.name, "Titel (2).epub")
            second.write_bytes(b"2")
            third = unique_path(target)
            self.assertEqual(third.name, "Titel (3).epub")
            self.assertEqual(target.read_bytes(), b"1")
            self.assertEqual(second.read_bytes(), b"2")
            self.assertNotEqual(os.stat(target).st_size, 0)


if __name__ == "__main__":
    unittest.main()
