"""Backup/Restore: ZIP-Inhalt, Validierung, Wiederherstellung, CLI (Todo 23)."""

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from test_epuby import make_epub

from epuby.core.backup import (
    DB_NAME,
    MANIFEST_NAME,
    BackupError,
    create_backup,
    inspect_backup,
    restore_backup,
)
from epuby.core.config import load_config
from epuby.core.library import Library


class _BackupFixture(unittest.TestCase):
    """Gemeinsames Setup: zwei EPUBs, Cover, Papierkorb und Konfigdatei."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.archive = self.root / "archive"
        self.archive.mkdir()
        make_epub(self.archive / "buch1.epub", title="Buch Eins")
        make_epub(self.archive / "buch2.epub", title="Buch Zwei", authors=("Kang, Han",))
        (self.archive / ".trash").mkdir()
        (self.archive / ".trash" / "alt.epub").write_bytes(b"alt")

        self.cfg_file = self.root / "config.toml"
        self.cfg_file.write_text(
            '[paths]\ndb = "db"\narchive = "archive"\nexport = "export"\n', encoding="utf-8"
        )
        self.cfg = load_config(self.cfg_file)
        self.lib = Library(config=self.cfg)
        self.lib.sync()

    def tearDown(self):
        self.lib.close()
        self.tmp.cleanup()

    def _backup(self, name: str = "sicherung") -> Path:
        return create_backup(self.cfg, self.root / name)["path"]

    def _titles(self) -> set[str]:
        return {b.title for b in self.lib.books()}


class BackupTest(_BackupFixture):
    def test_backup_contains_db_covers_archive_and_config(self):
        result = create_backup(self.cfg, self.root / "sicherung")
        target = self.root / "sicherung.zip"
        self.assertEqual(result["path"], target)
        self.assertGreater(result["size"], 0)
        self.assertEqual(result["books"], 2)
        self.assertEqual(result["epubs"], 2)

        with zipfile.ZipFile(target) as zf:
            names = set(zf.namelist())
            manifest = json.loads(zf.read(MANIFEST_NAME))
        self.assertIn(DB_NAME, names)
        self.assertIn("config.toml", names)
        self.assertIn("archive/buch1.epub", names)
        self.assertTrue(any(n.startswith("covers/") for n in names))
        self.assertFalse(any(".trash" in n for n in names))
        self.assertEqual(manifest["format"], 1)
        self.assertEqual(manifest["books"], 2)
        self.assertEqual(manifest["epubs"], 2)
        self.assertTrue(manifest["config"])
        self.assertTrue(manifest["created_at"])

    def test_backup_in_archive_does_not_include_itself(self):
        target = self.archive / "selbst.zip"
        result = create_backup(self.cfg, target)
        self.assertEqual(result["epubs"], 2)
        with zipfile.ZipFile(target) as zf:
            names = zf.namelist()
        self.assertFalse(any("selbst" in n for n in names))
        self.assertFalse(any(n.endswith(".tmp") for n in names))

    def test_restore_replaces_db_archive_and_covers(self):
        target = self._backup()
        book = self.lib.books()[0]
        self.lib.repo.update_book(book.id, title="Geändert")
        make_epub(self.archive / "extra.epub", title="Extra")
        (self.cfg.db_dir / "covers" / "extra.jpg").write_bytes(b"x")
        (self.archive / ".trash" / "neu.epub").write_bytes(b"neu")
        self.cfg_file.write_text(self.cfg_file.read_text() + "# lokal\n", encoding="utf-8")

        self.lib.close()
        result = restore_backup(self.cfg, target)
        self.lib = Library(config=self.cfg)

        self.assertEqual(result["books"], 2)
        self.assertEqual(self._titles(), {"Buch Eins", "Buch Zwei"})
        self.assertFalse((self.archive / "extra.epub").exists())
        self.assertFalse((self.cfg.db_dir / "covers" / "extra.jpg").exists())
        self.assertTrue((self.archive / ".trash" / "alt.epub").exists())
        self.assertTrue((self.archive / ".trash" / "neu.epub").exists())
        self.assertIn("# lokal", self.cfg_file.read_text())

    def test_restore_rejects_broken_zip_without_touching_data(self):
        bad = self.root / "kaputt.zip"
        bad.write_text("kein zip", encoding="utf-8")
        with self.assertRaises(BackupError):
            restore_backup(self.cfg, bad)
        self.assertEqual(self._titles(), {"Buch Eins", "Buch Zwei"})

    def test_restore_keeps_collections_and_assignments(self):
        book = self.lib.books()[0]
        cid = self.lib.repo.create_collection("Urlaub")
        other = self.lib.repo.create_collection("Lesekreis")
        self.lib.repo.add_books_to_collection(cid, [book.id])
        self.lib.repo.add_books_to_collection(other, [book.id])
        target = self._backup()

        self.lib.repo.delete_collection(cid)
        self.lib.repo.delete_collection(other)
        self.assertEqual(self.lib.repo.list_collections(), [])
        self.lib.close()
        restore_backup(self.cfg, target)
        self.lib = Library(config=self.cfg)

        collections = {c["name"]: c for c in self.lib.repo.list_collections()}
        self.assertEqual(set(collections), {"Urlaub", "Lesekreis"})
        self.assertEqual(self.lib.repo.collections_for_book(book.id), ["Lesekreis", "Urlaub"])
        self.assertEqual(collections["Urlaub"]["count"], 1)
        self.assertEqual(collections["Lesekreis"]["count"], 1)

    def test_restore_old_backup_without_collection_tables_starts_cleanly(self):
        self.lib.repo.conn.execute("DROP TABLE book_collections")
        self.lib.repo.conn.execute("DROP TABLE collections")
        self.lib.repo.conn.commit()
        target = self._backup()

        self.lib.close()
        restore_backup(self.cfg, target)
        self.lib = Library(config=self.cfg)
        self.assertEqual(self._titles(), {"Buch Eins", "Buch Zwei"})
        self.assertEqual(self.lib.repo.list_collections(), [])
        cid = self.lib.repo.create_collection("Neu")
        self.lib.repo.add_books_to_collection(cid, [self.lib.books()[0].id])
        self.assertEqual(self.lib.repo.list_collections()[0]["count"], 1)

    def test_restore_rejects_zip_without_manifest(self):
        bad = self.root / "fremd.zip"
        with zipfile.ZipFile(bad, "w") as zf:
            zf.writestr(DB_NAME, b"keine datenbank")
        with self.assertRaises(BackupError):
            inspect_backup(bad)
        with self.assertRaises(BackupError):
            restore_backup(self.cfg, bad)

    def test_restore_rejects_zip_with_invalid_database(self):
        bad = self.root / "defekt.zip"
        with zipfile.ZipFile(bad, "w") as zf:
            zf.writestr(MANIFEST_NAME, json.dumps({"format": 1}))
            zf.writestr(DB_NAME, b"keine datenbank")
        with self.assertRaises(BackupError):
            restore_backup(self.cfg, bad)

    def test_restore_rejects_path_traversal(self):
        bad = self.root / "boese.zip"
        with zipfile.ZipFile(bad, "w") as zf:
            zf.writestr(MANIFEST_NAME, json.dumps({"format": 1}))
            zf.writestr("../ausserhalb.epub", b"x")
        with self.assertRaises(BackupError):
            restore_backup(self.cfg, bad)
        self.assertFalse((self.root / "ausserhalb.epub").exists())


class BackupCliTest(_BackupFixture):
    """CLI-Einstiege ``-backup``/``-restore`` laufen ohne GUI."""

    def _run(self, argv: list[str]) -> str:
        from epuby.ui.app import run

        out = io.StringIO()
        with mock.patch.dict(os.environ, {"EPUBY_CONFIG": str(self.cfg_file)}):
            with contextlib.redirect_stdout(out):
                run(argv)
        return out.getvalue()

    def test_cli_backup_and_restore(self):
        target = self.root / "cli-sicherung.zip"
        output = self._run(["-backup", str(target)])
        self.assertIn("Sicherung erstellt", output)
        self.assertTrue(target.is_file())

        self.lib.repo.update_book(self.lib.books()[0].id, title="Geändert")
        self.lib.close()
        self._run(["-restore", str(target)])
        self.lib = Library(config=self.cfg)
        self.assertEqual(self._titles(), {"Buch Eins", "Buch Zwei"})

    def test_cli_backup_refuses_existing_file(self):
        target = self._backup()
        with self.assertRaises(SystemExit) as ctx:
            self._run(["-backup", str(target)])
        self.assertIn("existiert bereits", str(ctx.exception))

        output = self._run(["-backup", str(target), "--force"])
        self.assertIn("Sicherung erstellt", output)


if __name__ == "__main__":
    unittest.main()
