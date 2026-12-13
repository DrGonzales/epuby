"""Tests für epuby.core.config (Konfigdatei, Defaults, Migration) – Todo 4.

Aufruf:  .venv/bin/python -m unittest discover -s tests -v
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from epuby.core import config  # noqa: E402
from epuby.core.config import Config, load_config, migrate_legacy_data  # noqa: E402
from epuby.core.library import Library  # noqa: E402


class ConfigTest(unittest.TestCase):
    def test_defaults_and_file_created(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            cfg = load_config(path)
            self.assertTrue(path.is_file())
            self.assertEqual(cfg.db_dir, Path.home() / "epuby" / "db")
            self.assertEqual(cfg.archive_dir, Path.home() / "epuby" / "archive")
            self.assertEqual(cfg.export_dir, Path.home() / "epuby" / "export")
            self.assertEqual(cfg.source, path)
            # Erzeugte Datei ist parsebar und liefert dieselben Defaults
            cfg2 = load_config(path)
            self.assertEqual(cfg2.db_dir, cfg.db_dir)

    def test_custom_paths_relative_and_home(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            # Absolutpfad plattformabhängig wählen: "/tmp/export" ist auf Windows
            # nicht absolut (kein Laufwerk) und würde relativ aufgelöst werden.
            export_abs = "C:\\export" if os.name == "nt" else "/tmp/export"
            path.write_text(
                f'[paths]\ndb = "daten"\narchive = "~/buecher"\nexport = \'{export_abs}\'\n',
                encoding="utf-8",
            )
            cfg = load_config(path)
            self.assertEqual(cfg.db_dir, (Path(tmp) / "daten").resolve())
            self.assertEqual(cfg.archive_dir, Path.home() / "buecher")
            self.assertEqual(cfg.export_dir, Path(export_abs))

    def test_partial_config_fills_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.toml"
            path.write_text('[paths]\narchive = "arch"\n', encoding="utf-8")
            cfg = load_config(path)
            self.assertEqual(cfg.archive_dir, (Path(tmp) / "arch").resolve())
            self.assertEqual(cfg.db_dir, Path.home() / "epuby" / "db")
            self.assertEqual(cfg.export_dir, Path.home() / "epuby" / "export")

    def test_env_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "env.toml"
            path.write_text('[paths]\narchive = "arch"\n', encoding="utf-8")
            with mock.patch.dict(os.environ, {"EPUBY_CONFIG": str(path)}):
                cfg = load_config()
            self.assertEqual(cfg.source, path)
            self.assertEqual(cfg.archive_dir, (Path(tmp) / "arch").resolve())

    def test_portable_discovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "epuby.toml").write_text(
                '[paths]\ndb = "data"\narchive = "archive"\nexport = "export"\n', encoding="utf-8"
            )
            with (
                mock.patch.object(config, "PROJECT_ROOT", root),
                mock.patch.dict(os.environ, {}, clear=True),
            ):
                cfg = load_config()
            self.assertEqual(cfg.source, root / "epuby.toml")
            self.assertEqual(cfg.db_dir, (root / "data").resolve())
            self.assertEqual(cfg.archive_dir, (root / "archive").resolve())


class MigrationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.project = self.root / "project"
        (self.project / "data" / "covers").mkdir(parents=True)
        (self.project / "archive").mkdir(parents=True)
        (self.project / "data" / "library.db").write_bytes(b"db")
        (self.project / "data" / "covers" / "x.jpg").write_bytes(b"img")
        (self.project / "archive" / "buch.epub").write_bytes(b"epub")
        self.cfg = Config(
            db_dir=self.root / "home" / "db",
            archive_dir=self.root / "home" / "archive",
            export_dir=self.root / "home" / "export",
        )
        self.patcher = mock.patch.object(config, "PROJECT_ROOT", self.project)
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()
        self.tmp.cleanup()

    def test_moves_data_and_archive(self):
        stats = migrate_legacy_data(self.cfg)
        self.assertTrue((self.cfg.db_dir / "library.db").exists())
        self.assertTrue((self.cfg.db_dir / "covers" / "x.jpg").exists())
        self.assertTrue((self.cfg.archive_dir / "buch.epub").exists())
        self.assertFalse((self.project / "data" / "library.db").exists())
        self.assertFalse((self.project / "archive" / "buch.epub").exists())
        self.assertEqual(stats["epubs_moved"], 1)
        self.assertGreater(stats["db_moved"], 0)
        # idempotent: zweiter Lauf verschiebt nichts mehr
        stats2 = migrate_legacy_data(self.cfg)
        self.assertEqual(stats2, {"db_moved": 0, "epubs_moved": 0, "skipped": 0})

    def test_skips_when_target_has_own_data(self):
        self.cfg.db_dir.mkdir(parents=True)
        (self.cfg.db_dir / "library.db").write_bytes(b"own")
        self.cfg.archive_dir.mkdir(parents=True)
        (self.cfg.archive_dir / "own.epub").write_bytes(b"own")
        stats = migrate_legacy_data(self.cfg)
        self.assertEqual(stats["skipped"], 2)
        self.assertEqual((self.cfg.db_dir / "library.db").read_bytes(), b"own")
        self.assertTrue((self.project / "archive" / "buch.epub").exists())

    def test_noop_when_paths_equal_legacy(self):
        cfg = Config(
            db_dir=self.project / "data",
            archive_dir=self.project / "archive",
            export_dir=self.root / "export",
        )
        stats = migrate_legacy_data(cfg)
        self.assertEqual(stats, {"db_moved": 0, "epubs_moved": 0, "skipped": 0})
        self.assertTrue((self.project / "data" / "library.db").exists())


class LibraryConfigTest(unittest.TestCase):
    def test_library_uses_config_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg = Config(db_dir=root / "db", archive_dir=root / "arch", export_dir=root / "exp")
            cfg.archive_dir.mkdir()
            lib = Library(config=cfg)
            try:
                self.assertEqual(lib.data_dir, cfg.db_dir)
                self.assertEqual(lib.archive_dir, cfg.archive_dir)
                self.assertTrue((cfg.db_dir / "library.db").exists())
            finally:
                lib.close()

    def test_explicit_dirs_win_over_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg = Config(db_dir=root / "db", archive_dir=root / "arch", export_dir=root / "exp")
            explicit_archive = root / "explicit"
            explicit_archive.mkdir()
            lib = Library(explicit_archive, root / "data", config=cfg)
            try:
                self.assertEqual(lib.archive_dir, explicit_archive)
                self.assertEqual(lib.data_dir, root / "data")
            finally:
                lib.close()

    def test_library_creates_missing_archive_dir(self):
        """Frische Installation: Archiv-Ordner existiert noch nicht (kein Crash)."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg = Config(db_dir=root / "db", archive_dir=root / "arch", export_dir=root / "exp")
            lib = Library(config=cfg)
            try:
                self.assertTrue(cfg.archive_dir.is_dir())
                stats = lib.sync()
                self.assertEqual(stats["added"], 0)
            finally:
                lib.close()


if __name__ == "__main__":
    unittest.main()
