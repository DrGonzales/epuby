"""Tests für Wartungsscan, Bereinigungsaktionen und Orchestrierung (Todo 25)."""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from epuby.core.library import Library  # noqa: E402
from epuby.core.maintenance import (  # noqa: E402
    MaintenanceOptions,
    run_maintenance,
    scan_maintenance,
)
from epuby.core.storage import reader_cache_key  # noqa: E402
from tests.test_epuby import make_epub  # noqa: E402


class MaintenanceScanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.archive = root / "archive"
        self.data = root / "data"
        self.archive.mkdir()
        make_epub(self.archive / "buch1.epub", title="Drachenbuch", authors=("Müller, Anna",))
        make_epub(
            self.archive / "buch2.epub",
            title="Ritterbuch",
            authors=("Kang, Han",),
            cover=False,
        )
        self.lib = Library(self.archive, self.data)
        self.lib.sync()

    def tearDown(self):
        self.lib.close()
        self.tmp.cleanup()

    def scan(self):
        return scan_maintenance(self.archive, self.data, self.lib.repo.all_books())

    def make_reader_cache(self, book, name=None):
        key = name or reader_cache_key(book.path)
        cache = self.data / "reader" / key
        cache.mkdir(parents=True, exist_ok=True)
        (cache / "marker.bin").write_bytes(b"12345")
        return cache

    def test_clean_library_and_options_defaults(self):
        self.assertTrue(self.scan().is_clean)
        defaults = MaintenanceOptions()
        self.assertTrue(defaults.clean_covers)
        self.assertTrue(defaults.clean_reader_caches)
        self.assertTrue(defaults.repair_covers)
        self.assertTrue(defaults.sync)
        self.assertFalse(defaults.empty_trash)
        self.assertFalse(defaults.trash_invalid)

    def test_scan_lists_all_categories_without_changes(self):
        book = self.lib.books(query="drachen")[0]
        cover = self.data / book.cover_src
        cover.unlink()

        orphan = self.data / "covers" / "waise.png"
        orphan.write_bytes(b"12345")
        stale = self.data / "reader" / "alter_cache"
        stale.mkdir(parents=True)
        (stale / "a.bin").write_bytes(b"1234567")
        current = self.make_reader_cache(book)

        trash = self.archive / ".trash"
        trash.mkdir()
        (trash / "alt.epub").write_bytes(b"abc")

        self.lib.repo.upsert_book({"title": "Fehlt", "file_path": "weg.epub", "cover_path": ""})
        make_epub(self.archive / "neu.epub", title="Neu")
        kaputt = self.archive / "kaputt.epub"
        kaputt.write_bytes(b"kaputt")
        self.lib.repo.upsert_book({"title": "Kaputt", "file_path": "kaputt.epub", "cover_path": ""})

        scan = self.scan()

        self.assertEqual([item.rel for item in scan.orphan_covers], ["covers/waise.png"])
        self.assertEqual(scan.orphan_covers[0].size, 5)
        self.assertEqual([item.rel for item in scan.stale_reader_caches], ["reader/alter_cache"])
        self.assertEqual(scan.stale_reader_caches[0].size, 7)
        self.assertEqual([item.book_id for item in scan.missing_covers], [book.id])
        self.assertEqual(scan.missing_covers[0].title, "Drachenbuch")
        self.assertEqual([item.rel for item in scan.trash_files], [".trash/alt.epub"])
        self.assertEqual(scan.trash_files[0].size, 3)
        self.assertEqual([item.file_path for item in scan.missing_archive], ["weg.epub"])
        self.assertEqual([item.rel for item in scan.unindexed_epubs], ["neu.epub"])
        self.assertGreater(scan.unindexed_epubs[0].size, 0)
        self.assertEqual([item.rel for item in scan.invalid_epubs], ["kaputt.epub"])
        self.assertEqual(scan.invalid_epubs[0].size, 6)
        self.assertTrue(scan.invalid_epubs[0].reason)

        # Reine Vorschau: Dateien bleiben unangetastet.
        self.assertTrue(orphan.exists())
        self.assertTrue(stale.exists())
        self.assertTrue(current.exists())
        self.assertTrue((trash / "alt.epub").exists())
        self.assertTrue(kaputt.exists())
        self.assertFalse(cover.exists())

    def test_empty_folders_scan_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "archive"
            data = root / "data"
            archive.mkdir()
            data.mkdir()
            scan = scan_maintenance(archive, data, [])
            self.assertTrue(scan.is_clean)

    @unittest.skipUnless(hasattr(os, "symlink"), "Symlinks nicht verfügbar")
    def test_scan_ignores_symlinks(self):
        outside = Path(self.tmp.name) / "outside"
        outside.mkdir()
        target_file = outside / "ziel.txt"
        target_file.write_bytes(b"ziel")
        target_epub = outside / "ziel.epub"
        make_epub(target_epub, title="Ziel")
        try:
            os.symlink(target_file, self.data / "covers" / "link.png")
            os.symlink(target_file, self.archive / ".trash-link")
            os.symlink(target_epub, self.archive / "link.epub")
            (self.data / "reader").mkdir(exist_ok=True)
            os.symlink(outside, self.data / "reader" / "linkdir")
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks werden auf dieser Plattform nicht unterstützt")
        self.archive.mkdir(exist_ok=True)
        (self.archive / ".trash").mkdir(exist_ok=True)
        os.symlink(target_file, self.archive / ".trash" / "link.epub")

        scan = self.scan()

        self.assertEqual(scan.orphan_covers, [])
        self.assertEqual(scan.stale_reader_caches, [])
        self.assertEqual(scan.trash_files, [])
        self.assertEqual(scan.unindexed_epubs, [])
        self.assertEqual(scan.invalid_epubs, [])


class MaintenanceActionsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.archive = root / "archive"
        self.data = root / "data"
        self.archive.mkdir()
        make_epub(self.archive / "buch1.epub", title="Drachenbuch", authors=("Müller, Anna",))
        make_epub(
            self.archive / "buch2.epub",
            title="Ritterbuch",
            authors=("Kang, Han",),
            cover=False,
        )
        self.lib = Library(self.archive, self.data)
        self.lib.sync()

    def tearDown(self):
        self.lib.close()
        self.tmp.cleanup()

    def scan(self):
        return scan_maintenance(self.archive, self.data, self.lib.repo.all_books())

    def make_reader_cache(self, path, name):
        cache = self.data / "reader" / name
        cache.mkdir(parents=True, exist_ok=True)
        (cache / "marker.bin").write_bytes(b"123456")
        return cache

    def test_default_run_cleans_only_safe_categories_and_is_idempotent(self):
        book = self.lib.books(query="drachen")[0]
        cover = self.data / book.cover_src
        cover.unlink()
        orphan = self.data / "covers" / "waise.png"
        orphan.write_bytes(b"1234567")
        stale = self.make_reader_cache(book.path, "alter_cache")
        current = self.make_reader_cache(book.path, reader_cache_key(book.path))
        trash = self.archive / ".trash"
        trash.mkdir()
        trash_file = trash / "alt.epub"
        trash_file.write_bytes(b"abc")
        kaputt = self.archive / "kaputt.epub"
        kaputt.write_bytes(b"defekt")

        result = run_maintenance(self.archive, self.data)

        self.assertTrue(cover.exists())
        self.assertEqual(result.covers_repaired, 1)
        self.assertFalse(orphan.exists())
        self.assertEqual(result.orphan_covers_removed, 1)
        self.assertEqual(result.orphan_cover_bytes, 7)
        self.assertFalse(stale.exists())
        self.assertTrue(current.exists())
        self.assertEqual(result.stale_caches_removed, 1)
        self.assertEqual(result.stale_cache_bytes, 6)
        self.assertTrue(trash_file.exists())
        self.assertTrue(kaputt.exists())
        self.assertEqual(result.trash_files_removed, 0)
        self.assertEqual(result.invalid_epubs_moved, 0)
        self.assertEqual(result.freed_bytes, 13)
        self.assertTrue(result.library_changed)
        self.assertEqual(result.errors, [])

        second_scan = self.scan()
        self.assertEqual(second_scan.orphan_covers, [])
        self.assertEqual(second_scan.stale_reader_caches, [])
        self.assertEqual(second_scan.missing_covers, [])
        self.assertEqual([item.rel for item in second_scan.unindexed_epubs], ["kaputt.epub"])
        self.assertEqual(second_scan.invalid_epubs[0].rel, "kaputt.epub")
        self.assertEqual(len(second_scan.trash_files), 1)

        second = run_maintenance(self.archive, self.data)
        self.assertEqual(second.orphan_covers_removed, 0)
        self.assertEqual(second.stale_caches_removed, 0)
        self.assertEqual(second.covers_repaired, 0)
        self.assertEqual(second.freed_bytes, 0)

    def test_keeps_referenced_cover_and_current_reader_cache(self):
        book = self.lib.books(query="drachen")[0]
        cover = self.data / book.cover_src
        current = self.make_reader_cache(book.path, reader_cache_key(book.path))

        result = run_maintenance(
            self.archive,
            self.data,
            MaintenanceOptions(
                clean_covers=True,
                clean_reader_caches=True,
                repair_covers=False,
                sync=False,
            ),
        )

        self.assertTrue(cover.exists())
        self.assertTrue(current.exists())
        self.assertEqual(result.orphan_covers_removed, 0)
        self.assertEqual(result.stale_caches_removed, 0)

    def test_repair_missing_cover_works_without_sync_and_reports_errors(self):
        book = self.lib.books(query="drachen")[0]
        cover = self.data / book.cover_src
        cover.unlink()
        other = next(b for b in self.lib.books() if b.title == "Ritterbuch")
        self.lib.repo.update_book(other.id, cover_path="covers/weg.png")
        self.lib.repo.upsert_book(
            {
                "title": "Ohne Archiv",
                "file_path": "fehlt.epub",
                "cover_path": "covers/auch_weg.png",
            }
        )

        result = run_maintenance(
            self.archive,
            self.data,
            MaintenanceOptions(
                clean_covers=False,
                clean_reader_caches=False,
                repair_covers=True,
                sync=False,
            ),
        )

        self.assertEqual(result.covers_repaired, 1)
        self.assertTrue(cover.exists())
        self.assertEqual(len(result.errors), 2)
        joined = "\n".join(result.errors)
        self.assertIn("Ritterbuch", joined)
        self.assertIn("kein Cover", joined)
        self.assertIn("Ohne Archiv", joined)
        self.assertIn("fehlt.epub", joined)
        self.assertTrue(result.library_changed)

    def test_empty_trash_only_when_selected_and_keeps_folder(self):
        trash = self.archive / ".trash"
        trash.mkdir()
        old = trash / "alt.epub"
        old.write_bytes(b"12345")

        default = run_maintenance(
            self.archive,
            self.data,
            MaintenanceOptions(sync=False),
        )
        self.assertTrue(old.exists())
        self.assertEqual(default.trash_files_removed, 0)

        result = run_maintenance(
            self.archive,
            self.data,
            MaintenanceOptions(
                clean_covers=False,
                clean_reader_caches=False,
                repair_covers=False,
                sync=False,
                empty_trash=True,
            ),
        )

        self.assertFalse(old.exists())
        self.assertTrue(trash.is_dir())
        self.assertEqual(result.trash_files_removed, 1)
        self.assertEqual(result.trash_bytes_freed, 5)
        self.assertEqual(result.freed_bytes, 5)

    def test_invalid_epub_moves_to_trash_with_collision_and_removes_db_row(self):
        kaputt = self.archive / "kaputt.epub"
        kaputt.write_bytes(b"defekt")
        self.lib.repo.upsert_book({"title": "Kaputt", "file_path": "kaputt.epub", "cover_path": ""})
        trash = self.archive / ".trash"
        trash.mkdir()
        existing = trash / "kaputt.epub"
        existing.write_bytes(b"alt")
        kaputt2 = self.archive / "kaputt2.epub"
        kaputt2.write_bytes(b"xxx")

        result = run_maintenance(
            self.archive,
            self.data,
            MaintenanceOptions(
                clean_covers=False,
                clean_reader_caches=False,
                repair_covers=False,
                sync=False,
                trash_invalid=True,
            ),
        )

        self.assertFalse(kaputt.exists())
        self.assertFalse(kaputt2.exists())
        self.assertEqual(existing.read_bytes(), b"alt")
        self.assertEqual((trash / "kaputt (2).epub").read_bytes(), b"defekt")
        self.assertEqual((trash / "kaputt2.epub").read_bytes(), b"xxx")
        self.assertIsNone(
            next(
                (r for r in self.lib.repo.all_books() if r["file_path"] == "kaputt.epub"),
                None,
            )
        )
        self.assertEqual(result.invalid_epubs_moved, 2)
        self.assertEqual(result.invalid_epub_bytes, 9)
        self.assertEqual(result.freed_bytes, 0)
        self.assertTrue(result.library_changed)
        self.assertEqual(result.errors, [])

    def test_invalid_epub_stays_without_selection_and_sync_reports_failure(self):
        kaputt = self.archive / "kaputt.epub"
        kaputt.write_bytes(b"defekt")

        result = run_maintenance(
            self.archive,
            self.data,
            MaintenanceOptions(
                clean_covers=False,
                clean_reader_caches=False,
                repair_covers=False,
                sync=True,
            ),
        )

        self.assertTrue(kaputt.exists())
        self.assertEqual(result.invalid_epubs_moved, 0)
        self.assertEqual(result.sync.get("failed"), 1)

    def test_trash_invalid_then_empty_counts_freed_bytes_once(self):
        kaputt = self.archive / "kaputt.epub"
        kaputt.write_bytes(b"defekt")
        trash = self.archive / ".trash"
        trash.mkdir()
        existing = trash / "alt.epub"
        existing.write_bytes(b"12345")

        result = run_maintenance(
            self.archive,
            self.data,
            MaintenanceOptions(
                clean_covers=False,
                clean_reader_caches=False,
                repair_covers=False,
                sync=False,
                trash_invalid=True,
                empty_trash=True,
            ),
        )

        self.assertFalse(kaputt.exists())
        self.assertFalse(existing.exists())
        self.assertFalse((trash / "kaputt.epub").exists())
        self.assertTrue(trash.is_dir())
        self.assertEqual(result.invalid_epubs_moved, 1)
        self.assertEqual(result.trash_files_removed, 2)
        self.assertEqual(result.trash_bytes_freed, 11)
        self.assertEqual(result.freed_bytes, 11)

    def test_sync_cleans_missing_archive_and_adds_new_epub(self):
        book = self.lib.books(query="drachen")[0]
        make_epub(self.archive / "neu.epub", title="Neu")
        (self.archive / "buch2.epub").unlink()

        result = run_maintenance(
            self.archive,
            self.data,
            MaintenanceOptions(
                clean_covers=False,
                clean_reader_caches=False,
                repair_covers=False,
                sync=True,
            ),
        )

        self.assertEqual(result.sync["added"], 1)
        self.assertEqual(result.sync["removed"], 1)
        self.assertTrue(result.library_changed)
        titles = [b.title for b in self.lib.books()]
        self.assertIn("Neu", titles)
        self.assertNotIn("Ritterbuch", titles)
        self.assertIsNotNone(self.lib.get(book.id))
        self.assertEqual(self.lib.repo.count(), 2)

    def test_per_entry_error_does_not_stop_other_entries(self):
        cache1 = self.make_reader_cache(Path("x"), "cache1")
        cache2 = self.make_reader_cache(Path("x"), "cache2")
        real_rmtree = shutil.rmtree

        def failing_rmtree(path, *args, **kwargs):
            if Path(path).name == "cache1":
                raise OSError("keine Rechte")
            return real_rmtree(path, *args, **kwargs)

        with mock.patch("epuby.core.maintenance.actions.shutil.rmtree", side_effect=failing_rmtree):
            result = run_maintenance(
                self.archive,
                self.data,
                MaintenanceOptions(
                    clean_covers=False,
                    clean_reader_caches=True,
                    repair_covers=False,
                    sync=False,
                ),
            )

        self.assertTrue(cache1.exists())
        self.assertFalse(cache2.exists())
        self.assertEqual(result.stale_caches_removed, 1)
        self.assertEqual(len(result.errors), 1)
        self.assertIn("cache1", result.errors[0])
        self.assertIn("keine Rechte", result.errors[0])

        retry = run_maintenance(
            self.archive,
            self.data,
            MaintenanceOptions(
                clean_covers=False,
                clean_reader_caches=True,
                repair_covers=False,
                sync=False,
            ),
        )
        self.assertEqual(retry.stale_caches_removed, 1)
        self.assertFalse(cache1.exists())

    @unittest.skipUnless(hasattr(os, "symlink"), "Symlinks nicht verfügbar")
    def test_cleanup_never_follows_symlinks(self):
        outside = Path(self.tmp.name) / "outside"
        outside.mkdir()
        target = outside / "ziel.txt"
        target.write_bytes(b"123456")
        try:
            os.symlink(target, self.data / "covers" / "link.png")
            (self.data / "reader").mkdir(exist_ok=True)
            os.symlink(outside, self.data / "reader" / "linkdir")
            trash = self.archive / ".trash"
            trash.mkdir()
            os.symlink(target, trash / "link.epub")
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks werden auf dieser Plattform nicht unterstützt")

        result = run_maintenance(
            self.archive,
            self.data,
            MaintenanceOptions(
                clean_covers=True,
                clean_reader_caches=True,
                repair_covers=False,
                sync=False,
                empty_trash=True,
            ),
        )

        self.assertTrue(target.exists())
        self.assertTrue((self.data / "covers" / "link.png").is_symlink())
        self.assertTrue((self.data / "reader" / "linkdir").is_symlink())
        self.assertTrue((self.archive / ".trash" / "link.epub").is_symlink())
        self.assertEqual(result.orphan_covers_removed, 0)
        self.assertEqual(result.stale_caches_removed, 0)
        self.assertEqual(result.trash_files_removed, 0)
        self.assertEqual(result.errors, [])

    @unittest.skipUnless(hasattr(os, "symlink"), "Symlinks nicht verfügbar")
    def test_symlinked_trash_is_refused_for_invalid_and_empty(self):
        outside = Path(self.tmp.name) / "outside_trash"
        outside.mkdir()
        keep = outside / "kaputt.epub"
        keep.write_bytes(b"keep")
        try:
            os.symlink(outside, self.archive / ".trash")
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks werden auf dieser Plattform nicht unterstützt")
        kaputt = self.archive / "kaputt.epub"
        kaputt.write_bytes(b"defekt")

        result = run_maintenance(
            self.archive,
            self.data,
            MaintenanceOptions(
                clean_covers=False,
                clean_reader_caches=False,
                repair_covers=False,
                sync=False,
                trash_invalid=True,
                empty_trash=True,
            ),
        )

        self.assertTrue(kaputt.exists())
        self.assertTrue(keep.exists())
        self.assertEqual(result.invalid_epubs_moved, 0)
        self.assertEqual(result.trash_files_removed, 0)
        self.assertTrue(any("Symlink" in e for e in result.errors))


if __name__ == "__main__":
    unittest.main()
