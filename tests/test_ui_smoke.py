"""Smoke-Test: Alle UI-Module sind importierbar (Todo 3, UI-Modularisierung).

Aufruf:  .venv/bin/python -m unittest discover -s tests -v
"""

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))


class UiSmokeTest(unittest.TestCase):
    def test_ui_modules_importable(self):
        import epuby.ui.app as app
        import epuby.ui.components.books as books
        import epuby.ui.context as context
        import epuby.ui.theme as theme
        import epuby.ui.views.detail as detail
        import epuby.ui.views.library as library
        import epuby.ui.views.reader as reader

        self.assertTrue(callable(app.main))
        self.assertTrue(callable(app.run))
        self.assertTrue(callable(library.LibraryView))
        self.assertTrue(callable(detail.open_detail))
        self.assertTrue(callable(reader.open_reader))
        self.assertTrue(callable(context.AppContext))
        self.assertTrue(callable(books.book_card))
        self.assertTrue(callable(books.book_row))
        self.assertIsNotNone(theme.SEED)

    def test_launcher_scripts(self):
        import importlib.util

        import prototype  # deprecated Shim, bleibt übergangsweise
        from epuby.ui.app import main, run

        self.assertIs(prototype.main, main)
        self.assertIs(prototype.run, run)

        # epuby.py per Dateipfad laden (`import epuby` liefert das Package)
        spec = importlib.util.spec_from_file_location("epuby_launcher", PROJECT_ROOT / "epuby.py")
        launcher = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(launcher)
        self.assertIs(launcher.main, main)
        self.assertIs(launcher.run, run)

    def test_package_wins_over_launcher_script(self):
        import epuby

        self.assertTrue(epuby.__file__.endswith("__init__.py"))

    def test_entrypoint_module(self):
        import epuby.__main__ as entry
        from epuby.ui.app import run

        self.assertIs(entry.run, run)

    def test_controls_construct_headless(self):
        """Baut Toolbar/Karten/Detail-Dialog ohne Fenster (Stub-Page)."""
        import tempfile
        from pathlib import Path

        from epuby.core.config import Config
        from epuby.core.library import Book, Library
        from epuby.ui.components.books import book_card, book_row
        from epuby.ui.context import AppContext
        from epuby.ui.views.detail import open_detail
        from epuby.ui.views.library import LibraryView

        class StubPage:
            def __init__(self):
                self.services = []
                self.dialogs = []

            def show_dialog(self, dlg):
                self.dialogs.append(dlg)

            def pop_dialog(self):
                pass

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg = Config(db_dir=root / "db", archive_dir=root / "arch", export_dir=root / "exp")
            cfg.archive_dir.mkdir()
            lib = Library(config=cfg)
            try:
                ctx = AppContext(page=StubPage(), lib=lib, cfg=cfg)
                view = LibraryView(ctx, lambda b: None, lambda b: None)
                self.assertIsNotNone(view.toolbar)
                self.assertIsNotNone(view.content)
                self.assertIsNotNone(view.footer)
                self.assertIsNotNone(view.view_btn)

                book = Book(
                    id=1,
                    path=cfg.archive_dir / "x.epub",
                    title="Test",
                    authors=["Autor, Test"],
                    language="de",
                    pubdate="2020-01-01",
                    file_size=1_000_000,
                    cover_src="covers/x.jpg",
                )
                self.assertIsNotNone(book_card(book, lambda b: None))
                self.assertIsNotNone(book_row(book, lambda b: None, lambda b: None, lambda b: None))
                open_detail(ctx, book, on_changed=lambda: None)
                self.assertEqual(len(ctx.page.dialogs), 1)
            finally:
                lib.close()


class SplashTest(unittest.TestCase):
    def test_season_for_month(self):
        from epuby.ui.components.splash import season_for_month

        self.assertEqual(season_for_month(3), "fruehjahr")
        self.assertEqual(season_for_month(5), "fruehjahr")
        self.assertEqual(season_for_month(7), "sommer")
        self.assertEqual(season_for_month(10), "herbst")
        self.assertEqual(season_for_month(12), "winter")
        self.assertEqual(season_for_month(1), "winter")

    def test_show_splash_copies_image_and_overlays(self):
        import tempfile
        from datetime import date
        from pathlib import Path

        from epuby.ui.components.splash import season_for_month, show_splash

        class StubPage:
            def __init__(self):
                self.overlay = []
                self.tasks = []

            def update(self):
                pass

            def run_task(self, handler, *args, **kwargs):
                coro = handler(*args, **kwargs)
                coro.close()  # nicht ausführen; nur registrieren
                self.tasks.append(coro)

        with tempfile.TemporaryDirectory() as tmp:
            assets = Path(tmp) / "assets"
            page = StubPage()
            show_splash(page, assets, duration=0.01)
            self.assertEqual(len(page.overlay), 1)
            self.assertEqual(len(page.tasks), 1)
            season = season_for_month(date.today().month)
            self.assertTrue((assets / "splash" / f"{season}.png").exists())


class SelectionTest(unittest.TestCase):
    """Auswahl-Modus headless: Toggle, Persistenz über Filter, Prune, Leiste."""

    def setUp(self):
        import tempfile
        from pathlib import Path

        from epuby.core.config import Config
        from epuby.core.library import Library
        from epuby.ui.context import AppContext
        from epuby.ui.views.library import LibraryView

        class StubPage:
            def __init__(self):
                self.services = []

        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.cfg = Config(db_dir=root / "db", archive_dir=root / "arch", export_dir=root / "exp")
        self.lib = Library(config=self.cfg)
        for title, lang, author in (
            ("Alpha", "de", "Müller, Anna"),
            ("Beta", "en", "Kang, Han"),
            ("Gamma", "de", "Müller, Anna"),
        ):
            self.lib.repo.upsert_book(
                {
                    "title": title,
                    "language": lang,
                    "authors": [author],
                    "file_path": f"{title.lower()}.epub",
                }
            )
        self.ctx = AppContext(page=StubPage(), lib=self.lib, cfg=self.cfg)
        self.view = LibraryView(self.ctx, lambda b: None, lambda b: None)
        self.view.refresh()

    def tearDown(self):
        self.lib.close()
        self.tmp.cleanup()

    def _books(self):
        return {b.title: b for b in self.lib.books()}

    def test_mode_toggle_and_exit_clears(self):
        self.view.toggle_select_mode()
        self.assertTrue(self.view.state["select_mode"])
        self.assertTrue(self.view.selection_bar.visible)
        self.assertFalse(self.view.toolbar.visible)
        self.view._toggle_selection(self._books()["Alpha"])
        self.assertEqual(len(self.view.state["selected"]), 1)
        self.view.toggle_select_mode()  # Modus verlassen hebt Auswahl auf (Spec)
        self.assertFalse(self.view.state["select_mode"])
        self.assertEqual(self.view.state["selected"], set())
        self.assertFalse(self.view.selection_bar.visible)

    def test_selection_survives_filter_and_view_change(self):
        books = self._books()
        self.view.toggle_select_mode()
        self.view._toggle_selection(books["Alpha"])
        self.view._set_filter("language", "en")  # Alpha (de) wird ausgeblendet
        self.assertIn(books["Alpha"].id, self.view.state["selected"])
        self.view.toggle_view()  # Raster -> Liste
        self.assertIn(books["Alpha"].id, self.view.state["selected"])

    def test_select_all_visible_and_clear(self):
        self.view.toggle_select_mode()
        self.view._set_filter("language", "en")
        self.view.select_all_visible()
        self.assertEqual(self.view.state["selected"], {self._books()["Beta"].id})
        self.view.clear_selection()
        self.assertEqual(self.view.state["selected"], set())

    def test_prune_removes_deleted_ids(self):
        books = self._books()
        self.view.toggle_select_mode()
        self.view._toggle_selection(books["Alpha"])
        self.lib.repo.delete_book(books["Alpha"].id)
        self.view.refresh()
        self.assertNotIn(books["Alpha"].id, self.view.state["selected"])

    def test_selection_bar_count_and_buttons(self):
        books = self._books()
        self.view.toggle_select_mode()
        self.assertTrue(self.view.export_sel_btn.disabled)
        self.view._toggle_selection(books["Alpha"])
        self.view._toggle_selection(books["Beta"])
        self.assertEqual(self.view.selection_count.value, "2 ausgewählt")
        self.assertFalse(self.view.export_sel_btn.disabled)
        self.assertFalse(self.view.edit_sel_btn.disabled)
        self.assertFalse(self.view.delete_sel_btn.disabled)
        self.view.clear_selection()
        self.assertTrue(self.view.delete_sel_btn.disabled)


if __name__ == "__main__":
    unittest.main()
