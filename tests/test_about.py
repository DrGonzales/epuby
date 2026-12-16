"""Tests für den About-Dialog und die Versionsanzeige (Todo 22)."""

import platform
import sys
import tempfile
import unittest
from importlib.metadata import PackageNotFoundError
from pathlib import Path
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from epuby.core.config import Config  # noqa: E402
from epuby.core.version import FALLBACK_VERSION, app_version  # noqa: E402
from epuby.ui.components import about  # noqa: E402


class AboutEntriesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.cfg = Config(
            db_dir=root / "db",
            archive_dir=root / "archiv",
            export_dir=root / "export",
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_entries_include_version_runtime_and_paths(self):
        entries = dict(about.about_entries(self.cfg))
        self.assertEqual(entries["App-Version"], app_version())
        self.assertEqual(entries["Flet"], about.flet_version())
        self.assertEqual(entries["Python"], platform.python_version())
        self.assertEqual(entries["Datenbank"], str(self.cfg.db_dir))
        self.assertEqual(entries["Archiv"], str(self.cfg.archive_dir))
        self.assertEqual(entries["Lizenz"], "Apache 2.0")

    def test_version_label_prefixes_v(self):
        self.assertEqual(about.version_label(), f"v{app_version()}")

    def test_version_fallback_without_metadata(self):
        with mock.patch("epuby.core.version.version", side_effect=PackageNotFoundError("epuby")):
            self.assertEqual(app_version(), FALLBACK_VERSION)

    def test_repository_url_and_opening(self):
        self.assertEqual(about.REPO_URL, "https://github.com/DrGonzales/epuby")
        with mock.patch("webbrowser.open") as opened:
            self.assertEqual(about.open_repository(), about.REPO_URL)
        opened.assert_called_once_with(about.REPO_URL)


if __name__ == "__main__":
    unittest.main()
