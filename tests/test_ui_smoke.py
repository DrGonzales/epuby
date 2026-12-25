"""Smoke-Test: Alle UI-Module sind importierbar (Todo 3, UI-Modularisierung).

Aufruf:  .venv/bin/python -m unittest discover -s tests -v
"""

import asyncio
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))


class ShortcutsDialogTest(unittest.TestCase):
    """Hilfe-Dialog und F1-Handler der Bibliothek (Todo 28)."""

    class StubPage:
        def __init__(self):
            self.dialogs = []

        def show_dialog(self, dialog):
            self.dialogs.append(dialog)

        def pop_dialog(self):
            if self.dialogs:
                self.dialogs.pop()

        def update(self):
            pass

    def setUp(self):
        self.page = self.StubPage()

    def test_dialog_lists_all_sections_and_closes(self):
        from epuby.ui.components.shortcuts import build_shortcuts_dialog

        dialog = build_shortcuts_dialog(self.page)
        self.page.show_dialog(dialog)
        texts = _all_texts(dialog)
        for expected in (
            "Tastenkürzel",
            "Bibliothek",
            "Detail-Dialog",
            "Reader",
            "Dialoge",
            "Strg+F",
            "Strg+S",
            "Alt+Links",
            "Bild auf / Pfeil hoch",
            "Bild ab / Leertaste / Pfeil runter",
            "Vorherige Seite",
            "Nächste Seite",
            "F11",
            "F1",
            "Esc",
            "Dialog schließen (übernimmt keine Änderungen)",
        ):
            self.assertIn(expected, texts)
        self.assertNotIn("Strg+Shift+L", texts)
        self.assertNotIn("Raster/Liste umschalten", texts)
        _find_button(dialog, "Schließen").on_click(None)
        self.assertEqual(self.page.dialogs, [])

    def test_f1_opens_help_and_dialog_guard_blocks(self):
        from types import SimpleNamespace

        import flet as ft

        from epuby.ui.app import build_library_keyboard_handler

        def event(key, **mods):
            return SimpleNamespace(
                key=key,
                ctrl=mods.get("ctrl", False),
                shift=mods.get("shift", False),
                alt=mods.get("alt", False),
                meta=mods.get("meta", False),
            )

        opened = []
        handled = []
        handler = build_library_keyboard_handler(
            self.page, lambda: opened.append(True), handled.append
        )

        handler(event("F1"))
        self.assertEqual(opened, [True])
        self.assertEqual(handled, [])

        handler(event("a", ctrl=True))
        self.assertEqual(len(handled), 1)

        self.page.dialogs.append(ft.AlertDialog(title=ft.Text("Offen")))
        handler(event("F1"))
        handler(event("a", ctrl=True))
        self.assertEqual(opened, [True])
        self.assertEqual(len(handled), 1)
        self.assertEqual(len(self.page.dialogs), 1)

        handler(event("Escape"))
        self.assertEqual(self.page.dialogs, [])

        self.page.dialogs[:] = [ft.SnackBar(ft.Text("Hinweis"))]
        handler(event("F1"))
        self.assertEqual(opened, [True, True])

    def test_f1_opens_help_and_esc_closes_it(self):
        from types import SimpleNamespace

        from epuby.ui.app import build_library_keyboard_handler
        from epuby.ui.components.shortcuts import build_shortcuts_dialog

        def event(key):
            return SimpleNamespace(key=key, ctrl=False, shift=False, alt=False, meta=False)

        page = self.page
        handler = build_library_keyboard_handler(
            page, lambda: page.show_dialog(build_shortcuts_dialog(page))
        )
        handler(event("F1"))
        self.assertEqual(len(page.dialogs), 1)
        handler(event("Escape"))
        self.assertEqual(page.dialogs, [])


class UiSmokeTest(unittest.TestCase):
    def test_ui_modules_importable(self):
        import epuby.ui.app as app
        import epuby.ui.components.author_rename as author_rename
        import epuby.ui.components.books as books
        import epuby.ui.components.collections as collections
        import epuby.ui.components.context_menu as context_menu
        import epuby.ui.components.maintenance as maintenance
        import epuby.ui.components.shortcuts as shortcut_dialog
        import epuby.ui.context as context
        import epuby.ui.pagination as pagination
        import epuby.ui.shortcuts as shortcuts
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
        self.assertTrue(callable(author_rename.open_author_rename_dialog))
        self.assertTrue(callable(collections.open_assign_collections_dialog))
        self.assertTrue(callable(collections.open_manage_collections_dialog))
        self.assertTrue(callable(books.book_card))
        self.assertTrue(callable(shortcut_dialog.build_shortcuts_dialog))
        self.assertTrue(callable(maintenance.open_maintenance_dialog))
        self.assertTrue(callable(shortcuts.matches))
        self.assertTrue(callable(pagination.page_count))
        self.assertIsNotNone(theme.SEED)
        self.assertTrue(callable(context_menu.book_context_menu))

    def test_launcher_scripts(self):
        import importlib.util

        from epuby.ui.app import main, run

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
        from epuby.ui.components.books import book_card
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
                view = LibraryView(ctx, lambda b: None)
                self.assertIsNotNone(view.toolbar)
                self.assertIsNotNone(view.content)
                self.assertIsNotNone(view.footer)
                self.assertFalse(hasattr(view, "view_btn"))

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
                open_detail(ctx, book, on_changed=lambda: None)
                self.assertEqual(len(ctx.page.dialogs), 1)
            finally:
                lib.close()


class ReaderThemeTest(unittest.TestCase):
    """Lesepaletten: Kontrast, Temperatur und Fallback (Change improve-reader-comfort)."""

    def test_contrast_for_all_schemes_and_temperatures(self):
        from epuby.ui.theme import contrast_ratio, reader_palette

        for scheme in ("hell", "sepia", "dunkel"):
            for temperature in (-1.0, 0.0, 1.0):
                palette = reader_palette(scheme, temperature)
                with self.subTest(scheme=scheme, temperature=temperature):
                    self.assertGreaterEqual(contrast_ratio(palette.text, palette.background), 4.5)
                    self.assertGreaterEqual(contrast_ratio(palette.accent, palette.background), 4.5)

    def test_unknown_scheme_falls_back_to_hell(self):
        from epuby.ui.theme import reader_palette

        self.assertEqual(reader_palette("unbekannt", 0), reader_palette("hell", 0))

    def test_temperature_moves_background_cold_to_warm(self):
        from epuby.ui.theme import reader_palette

        cold = reader_palette("hell", -1)
        warm = reader_palette("hell", 1)
        cold_r = int(cold.background[1:3], 16)
        cold_b = int(cold.background[5:7], 16)
        warm_r = int(warm.background[1:3], 16)
        warm_b = int(warm.background[5:7], 16)
        self.assertLess(cold_r, warm_r)
        self.assertGreater(cold_b, warm_b)

    def test_temperature_is_clamped_and_invalid_is_neutral(self):
        from epuby.ui.theme import reader_palette

        self.assertEqual(reader_palette("hell", 5), reader_palette("hell", 1))
        self.assertEqual(reader_palette("hell", "quatsch"), reader_palette("hell", 0))


class ReaderViewTest(unittest.TestCase):
    """ReaderView headless: Aufbau, Einstellungen, Position (Change improve-reader-comfort)."""

    class StubPage:
        def __init__(self):
            from types import SimpleNamespace

            self.services = []
            self.dialogs = []
            self.updates = 0
            self.window = SimpleNamespace(full_screen=False)

        def show_dialog(self, dialog):
            self.dialogs.append(dialog)

        def pop_dialog(self):
            if self.dialogs:
                self.dialogs.pop()

        def update(self):
            self.updates += 1

        def run_task(self, handler, *args, **kwargs):
            coro = handler(*args, **kwargs)
            coro.close()

    def setUp(self):
        from epuby.core.config import Config
        from epuby.core.library import Library
        from tests.test_epuby import make_epub

        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.cfg = Config(db_dir=root / "db", archive_dir=root / "arch", export_dir=root / "exp")
        self.cfg.archive_dir.mkdir()
        make_epub(self.cfg.archive_dir / "lesen.epub", title="Leseansicht")
        self.lib = Library(config=self.cfg)
        self.lib.sync()
        self.book = self.lib.books()[0]
        from epuby.ui.context import AppContext

        self.page = self.StubPage()
        self.ctx = AppContext(page=self.page, lib=self.lib, cfg=self.cfg)

    def tearDown(self):
        self.lib.close()
        self.tmp.cleanup()

    @staticmethod
    def _scroll_event(extent=600.0, viewport=600.0, pixels=0.0, event_type=None):
        """Simuliert ein Flet-OnScrollEvent mit Viewport- und Inhaltshöhe."""
        from types import SimpleNamespace

        import flet as ft

        return SimpleNamespace(
            event_type=event_type or ft.ScrollType.UPDATE,
            pixels=float(pixels),
            min_scroll_extent=0.0,
            max_scroll_extent=max(0.0, float(extent) - float(viewport)),
            viewport_dimension=float(viewport),
            extent_total=float(extent),
        )

    @staticmethod
    def _size_event(height, width=720.0):
        """Simuliert ein Flet-LayoutSizeChangeEvent (gerenderte Größe)."""
        from types import SimpleNamespace

        return SimpleNamespace(width=float(width), height=float(height))

    def _measure(self, view, height, viewport=None):
        """Liefert Größenereignisse; der programmatische Scroll gilt als beendet."""
        if viewport is not None:
            view._on_viewport_size(self._size_event(viewport))
        view._on_content_size(self._size_event(height))
        view._syncing = False

    def test_view_build_and_settings(self):
        from types import SimpleNamespace

        from epuby.ui.views.reader import ReaderView

        closed = []
        view = ReaderView(self.ctx, self.book, lambda: closed.append(True))
        self.assertTrue(view.chapters)
        self.assertIn("Kapitel 1", view.md.value)
        self.assertEqual(view.state["idx"], 0)
        self.assertEqual(view.state["scheme"], "hell")
        self.assertIsNotNone(view.control)
        self.assertIsNotNone(view.appbar)

        view._change_font(2)
        self.assertEqual(view.state["font"], 18)
        self.assertEqual(self.lib.repo.get_setting("reader.font_size"), "18")

        self.assertEqual(view.state["width"], 720)
        self.assertEqual(view.width_container.width, 720)
        view._change_width(SimpleNamespace(control=SimpleNamespace(value=880)))
        self.assertEqual(view.state["width"], 880)
        self.assertEqual(view.width_container.width, 880)
        self.assertEqual(view.divider.width, 880)
        view._save_width(None)
        self.assertEqual(self.lib.repo.get_setting("reader.line_width"), "880")

        view._change_scheme(SimpleNamespace(control=SimpleNamespace(value="sepia")))
        self.assertEqual(view.state["scheme"], "sepia")
        self.assertEqual(self.lib.repo.get_setting("reader.scheme"), "sepia")

        view._change_temperature(SimpleNamespace(control=SimpleNamespace(value=0.4)))
        view._save_temperature(None)
        self.assertAlmostEqual(view.state["temperature"], 0.4)
        self.assertEqual(self.lib.repo.get_setting("reader.temperature"), "0.40")

        import flet as ft

        self._measure(view, 1800)
        view._on_scroll(self._scroll_event(extent=1800, pixels=600, event_type=ft.ScrollType.END))
        self.assertEqual(view.state["pages"], 3)
        self.assertEqual(view.state["page"], 1)
        self.assertEqual(view.page_label.value, "Seite 2 von 3")
        self.assertEqual(
            self.lib.repo.get_reading_position(self.book.id),
            {"chapter": 0, "page": 1},
        )
        view.close()
        self.assertEqual(closed, [True])
        self.assertEqual(
            self.lib.repo.get_reading_position(self.book.id),
            {"chapter": 0, "page": 1},
        )

    def test_view_restores_settings_and_position(self):
        from epuby.ui.views.reader import ReaderView

        self.lib.repo.set_setting("reader.scheme", "dunkel")
        self.lib.repo.set_setting("reader.temperature", "0.20")
        self.lib.repo.set_setting("reader.font_size", "20")
        self.lib.repo.set_setting("reader.line_width", "860")
        self.lib.repo.save_reading_position(self.book.id, 0, 7)

        view = ReaderView(self.ctx, self.book, lambda: None)
        self.assertEqual(view.state["scheme"], "dunkel")
        self.assertAlmostEqual(view.state["temperature"], 0.2)
        self.assertEqual(view.state["font"], 20)
        self.assertEqual(view.state["width"], 860)
        self.assertEqual(view.width_container.width, 860)
        self.assertEqual(view.state["page"], 7)
        self._measure(view, 4800)
        self.assertEqual(view.state["pages"], 8)
        self.assertEqual(view.page_label.value, "Seite 8 von 8")
        view.close()

    def test_first_open_inherits_dark_app_theme_without_saving(self):
        import flet as ft

        from epuby.ui.views.reader import ReaderView

        self.page.theme_mode = ft.ThemeMode.DARK
        view = ReaderView(self.ctx, self.book, lambda: None)
        self.assertEqual(view.state["scheme"], "dunkel")
        self.assertEqual(view.palette.background, "#191A1C")
        self.assertEqual(self.lib.repo.get_setting("reader.scheme"), "")
        view.close()

    def test_first_open_inherits_light_app_theme(self):
        import flet as ft

        from epuby.ui.views.reader import ReaderView

        self.page.theme_mode = ft.ThemeMode.LIGHT
        view = ReaderView(self.ctx, self.book, lambda: None)
        self.assertEqual(view.state["scheme"], "hell")
        self.assertEqual(self.lib.repo.get_setting("reader.scheme"), "")
        view.close()

    def test_unknown_stored_scheme_falls_back_to_app_theme(self):
        import flet as ft

        from epuby.ui.views.reader import ReaderView

        self.page.theme_mode = ft.ThemeMode.DARK
        self.lib.repo.set_setting("reader.scheme", "unbekannt")
        view = ReaderView(self.ctx, self.book, lambda: None)
        self.assertEqual(view.state["scheme"], "dunkel")
        view.close()

    def test_saved_scheme_has_priority_over_app_theme(self):
        import flet as ft

        from epuby.ui.views.reader import ReaderView

        self.page.theme_mode = ft.ThemeMode.DARK
        self.lib.repo.set_setting("reader.scheme", "sepia")
        view = ReaderView(self.ctx, self.book, lambda: None)
        self.assertEqual(view.state["scheme"], "sepia")
        view.close()

    def test_scheme_change_leaves_app_theme_unchanged(self):
        from types import SimpleNamespace

        import flet as ft

        from epuby.ui.views.reader import ReaderView

        self.page.theme_mode = ft.ThemeMode.DARK
        view = ReaderView(self.ctx, self.book, lambda: None)
        view._change_scheme(SimpleNamespace(control=SimpleNamespace(value="hell")))
        self.assertEqual(view.state["scheme"], "hell")
        self.assertEqual(self.lib.repo.get_setting("reader.scheme"), "hell")
        self.assertEqual(self.page.theme_mode, ft.ThemeMode.DARK)
        view.close()

    def test_width_clamped(self):
        from epuby.ui.views.reader import _clamp_width

        self.assertEqual(_clamp_width(100), 480)
        self.assertEqual(_clamp_width(2000), 900)
        self.assertEqual(_clamp_width(733), 740)
        self.assertEqual(_clamp_width(720), 720)

    def test_zen_enter_and_exit(self):
        from types import SimpleNamespace

        from epuby.ui.views.reader import ReaderView

        view = ReaderView(self.ctx, self.book, lambda: None)
        self.assertFalse(view.state["zen"])
        view._enter_zen()
        self.assertTrue(view.state["zen"])
        self.assertIsNone(self.page.appbar)
        self.assertFalse(view.toolbar.visible)
        self.assertFalse(view.divider.visible)
        self.assertTrue(view.zen_exit.visible)
        self.assertTrue(self.page.window.full_screen)

        view._on_keyboard(SimpleNamespace(key="Escape"))
        self.assertFalse(view.state["zen"])
        self.assertIs(self.page.appbar, view.appbar)
        self.assertTrue(view.toolbar.visible)
        self.assertTrue(view.divider.visible)
        self.assertFalse(view.zen_exit.visible)
        self.assertFalse(self.page.window.full_screen)
        view.close()

    def test_zen_restores_previous_fullscreen(self):
        from epuby.ui.views.reader import ReaderView

        self.page.window.full_screen = True
        view = ReaderView(self.ctx, self.book, lambda: None)
        view._enter_zen()
        view._exit_zen()
        self.assertTrue(self.page.window.full_screen)
        view.close()

    def test_close_from_zen_restores_chrome(self):
        from epuby.ui.views.reader import ReaderView

        closed = []
        view = ReaderView(self.ctx, self.book, lambda: closed.append(True))
        view._enter_zen()
        view.close()
        self.assertEqual(closed, [True])
        self.assertFalse(self.page.window.full_screen)
        self.assertIs(self.page.appbar, view.appbar)
        self.assertTrue(view.toolbar.visible)

    def test_zen_not_persisted(self):
        from epuby.ui.views.reader import ReaderView

        first = ReaderView(self.ctx, self.book, lambda: None)
        first._enter_zen()
        first.close()
        second = ReaderView(self.ctx, self.book, lambda: None)
        self.assertFalse(second.state["zen"])
        second.close()

    def test_keyboard_handler_installed_and_cleaned_up(self):
        from epuby.ui.views.reader import ReaderView

        view = ReaderView(self.ctx, self.book, lambda: None)
        self.assertEqual(self.page.on_keyboard_event, view._on_keyboard)
        view.close()
        self.assertIsNone(self.page.on_keyboard_event)

    def test_escape_closes_dialog_and_keeps_zen(self):
        import flet as ft

        from epuby.ui.views.reader import ReaderView

        view = ReaderView(self.ctx, self.book, lambda: None)
        view._enter_zen()
        view._on_keyboard(_key_event("F1"))
        alerts = [d for d in self.page.dialogs if isinstance(d, ft.AlertDialog)]
        self.assertEqual(len(alerts), 1)

        view._on_keyboard(_key_event("Escape"))
        self.assertFalse(any(isinstance(d, ft.AlertDialog) for d in self.page.dialogs))
        self.assertTrue(view.state["zen"])
        self.assertIsNone(self.page.appbar)
        self.assertTrue(self.page.window.full_screen)

        view._on_keyboard(_key_event("Escape"))
        self.assertFalse(view.state["zen"])
        self.assertIs(self.page.appbar, view.appbar)
        self.assertFalse(self.page.window.full_screen)
        view.close()

    def test_shortcuts_appbar_button_opens_dialog(self):
        import flet as ft

        from epuby.ui.views.reader import ReaderView

        view = ReaderView(self.ctx, self.book, lambda: None)
        self.assertIn("Tastenkürzel", view.shortcuts_btn.tooltip)
        self.assertIn("F1", view.shortcuts_btn.tooltip)

        view.shortcuts_btn.on_click(None)
        alerts = [d for d in self.page.dialogs if isinstance(d, ft.AlertDialog)]
        self.assertEqual(len(alerts), 1)
        self.assertIn("Tastenkürzel", _all_texts(alerts[0]))

        # Kein zweiter Dialog, solange der Help-Dialog offen ist.
        view.shortcuts_btn.on_click(None)
        self.assertEqual(len([d for d in self.page.dialogs if isinstance(d, ft.AlertDialog)]), 1)

        view._on_keyboard(_key_event("Escape"))
        self.assertEqual([d for d in self.page.dialogs if isinstance(d, ft.AlertDialog)], [])
        view.close()

    def _two_chapter_book(self):
        import zipfile

        from tests.test_epuby import CONTAINER

        path = self.cfg.archive_dir / "mehr.epub"
        opf = """<?xml version="1.0"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">
 <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
  <dc:identifier id="uid">urn:isbn:9780000000099</dc:identifier>
  <dc:title>Mehrkapitel</dc:title>
  <dc:creator>Autor, Test</dc:creator>
  <dc:language>de</dc:language>
 </metadata>
 <manifest>
  <item id="ch1" href="ch1.xhtml" media-type="application/xhtml+xml"/>
  <item id="ch2" href="ch2.xhtml" media-type="application/xhtml+xml"/>
 </manifest>
 <spine><itemref idref="ch1"/><itemref idref="ch2"/></spine>
</package>"""
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("mimetype", "application/epub+zip")
            zf.writestr("META-INF/container.xml", CONTAINER)
            zf.writestr("OEBPS/content.opf", opf)
            zf.writestr("OEBPS/ch1.xhtml", "<html><body><p>Kapitel 1</p></body></html>")
            zf.writestr("OEBPS/ch2.xhtml", "<html><body><p>Kapitel 2</p></body></html>")
        self.lib.sync()
        return next(b for b in self.lib.books() if b.title == "Mehrkapitel")

    def test_keyboard_chapter_navigation_and_bounds(self):
        from epuby.ui.views.reader import ReaderView

        book = self._two_chapter_book()
        view = ReaderView(self.ctx, book, lambda: None)
        self.assertEqual(len(view.chapters), 2)
        self.assertEqual(view.state["idx"], 0)

        view._on_keyboard(_key_event("ArrowRight", alt=True))
        self.assertEqual(view.state["idx"], 1)
        self.assertEqual(self.lib.repo.get_reading_position(book.id)["chapter"], 1)

        view._on_keyboard(_key_event("ArrowRight", alt=True))
        self.assertEqual(view.state["idx"], 1)

        view._on_keyboard(_key_event("ArrowLeft", alt=True))
        self.assertEqual(view.state["idx"], 0)
        view._on_keyboard(_key_event("ArrowLeft", alt=True))
        self.assertEqual(view.state["idx"], 0)
        self.assertEqual(self.lib.repo.get_reading_position(book.id)["chapter"], 0)
        view.close()

    def test_keyboard_zen_toggle_and_escape(self):
        from epuby.ui.views.reader import ReaderView

        view = ReaderView(self.ctx, self.book, lambda: None)
        view._on_keyboard(_key_event("F11"))
        self.assertTrue(view.state["zen"])
        self.assertIsNone(self.page.appbar)
        self.assertTrue(self.page.window.full_screen)

        view._on_keyboard(_key_event("F11"))
        self.assertFalse(view.state["zen"])
        self.assertIs(self.page.appbar, view.appbar)
        self.assertFalse(self.page.window.full_screen)

        view._on_keyboard(_key_event("F11"))
        view._on_keyboard(_key_event("Escape"))
        self.assertFalse(view.state["zen"])
        self.assertIs(self.page.appbar, view.appbar)
        view.close()

    def test_keyboard_font_and_width(self):
        from epuby.ui.views.reader import ReaderView

        view = ReaderView(self.ctx, self.book, lambda: None)
        view._on_keyboard(_key_event("+", ctrl=True, shift=True))
        self.assertEqual(view.state["font"], 18)
        self.assertEqual(self.lib.repo.get_setting("reader.font_size"), "18")
        view._on_keyboard(_key_event("-", ctrl=True))
        self.assertEqual(view.state["font"], 16)
        self.assertEqual(self.lib.repo.get_setting("reader.font_size"), "16")

        view.state["font"] = 26
        view._on_keyboard(_key_event("+", ctrl=True))
        self.assertEqual(view.state["font"], 28)
        view._on_keyboard(_key_event("+", ctrl=True))
        self.assertEqual(view.state["font"], 28)
        view.state["font"] = 14
        view._on_keyboard(_key_event("-", ctrl=True))
        self.assertEqual(view.state["font"], 12)
        view._on_keyboard(_key_event("-", ctrl=True))
        self.assertEqual(view.state["font"], 12)

        view._on_keyboard(_key_event("ArrowRight", ctrl=True))
        self.assertEqual(view.state["width"], 740)
        self.assertEqual(view.width_container.width, 740)
        self.assertEqual(self.lib.repo.get_setting("reader.line_width"), "740")
        view._on_keyboard(_key_event("ArrowLeft", ctrl=True))
        self.assertEqual(view.state["width"], 720)
        self.assertEqual(self.lib.repo.get_setting("reader.line_width"), "720")

        view.state["width"] = 890
        view._on_keyboard(_key_event("ArrowRight", ctrl=True))
        self.assertEqual(view.state["width"], 900)
        self.assertEqual(self.lib.repo.get_setting("reader.line_width"), "900")
        view._on_keyboard(_key_event("ArrowRight", ctrl=True))
        self.assertEqual(view.state["width"], 900)
        view.state["width"] = 490
        view._on_keyboard(_key_event("ArrowLeft", ctrl=True))
        self.assertEqual(view.state["width"], 480)
        self.assertEqual(self.lib.repo.get_setting("reader.line_width"), "480")
        view._on_keyboard(_key_event("ArrowLeft", ctrl=True))
        self.assertEqual(view.state["width"], 480)
        view.close()

    def test_keyboard_scheme_and_temperature(self):
        from epuby.ui.views.reader import ReaderView

        view = ReaderView(self.ctx, self.book, lambda: None)
        view._on_keyboard(_key_event("2", ctrl=True))
        self.assertEqual(view.state["scheme"], "sepia")
        self.assertEqual(self.lib.repo.get_setting("reader.scheme"), "sepia")
        view._on_keyboard(_key_event("3", ctrl=True))
        self.assertEqual(view.state["scheme"], "dunkel")
        view._on_keyboard(_key_event("1", ctrl=True))
        self.assertEqual(view.state["scheme"], "hell")
        self.assertEqual(self.lib.repo.get_setting("reader.scheme"), "hell")

        view._on_keyboard(_key_event("ArrowUp", alt=True))
        self.assertAlmostEqual(view.state["temperature"], 0.1)
        self.assertEqual(self.lib.repo.get_setting("reader.temperature"), "0.10")
        view._on_keyboard(_key_event("ArrowDown", alt=True))
        self.assertAlmostEqual(view.state["temperature"], 0.0)
        self.assertEqual(self.lib.repo.get_setting("reader.temperature"), "0.00")

        view.state["temperature"] = 0.95
        view._on_keyboard(_key_event("ArrowUp", alt=True))
        self.assertEqual(view.state["temperature"], 1.0)
        self.assertEqual(self.lib.repo.get_setting("reader.temperature"), "1.00")
        view._on_keyboard(_key_event("ArrowUp", alt=True))
        self.assertEqual(view.state["temperature"], 1.0)

        view.state["temperature"] = -0.95
        view._on_keyboard(_key_event("ArrowDown", alt=True))
        self.assertEqual(view.state["temperature"], -1.0)
        self.assertEqual(self.lib.repo.get_setting("reader.temperature"), "-1.00")
        view._on_keyboard(_key_event("ArrowDown", alt=True))
        self.assertEqual(view.state["temperature"], -1.0)
        view.close()

    def test_keyboard_page_turning_f1_and_dialog_guard(self):
        import flet as ft

        from epuby.ui.views.reader import ReaderView

        book = self._two_chapter_book()
        view = ReaderView(self.ctx, book, lambda: None)
        self._measure(view, 1800)
        for key in ("PageDown", " ", "ArrowDown"):
            view._on_keyboard(_key_event(key))
        self.assertEqual(view.state["idx"], 1)  # Kapitelgrenze vorwärts
        self.assertEqual(view.state["page"], 0)
        self._measure(view, 600)  # Kapitel 1 vermessen (1 Seite)
        view._on_keyboard(_key_event("ArrowUp"))
        self.assertEqual((view.state["idx"], view.state["page"]), (0, 2))
        self._measure(view, 1800)  # Kapitel 0 erneut vermessen
        view._on_keyboard(_key_event("PageUp"))
        self.assertEqual(view.state["page"], 1)
        self.assertAlmostEqual(view.state["temperature"], 0.0)
        self.assertEqual(self.page.dialogs, [])

        view._on_keyboard(_key_event("F1"))
        self.assertEqual(len(self.page.dialogs), 1)
        self.assertIsInstance(self.page.dialogs[-1], ft.AlertDialog)
        self.assertIn("Tastenkürzel", _all_texts(self.page.dialogs[-1]))

        view._on_keyboard(_key_event("2", ctrl=True))
        view._on_keyboard(_key_event("ArrowRight", alt=True))
        view._on_keyboard(_key_event("PageDown"))
        self.assertEqual(view.state["scheme"], "hell")
        self.assertEqual(view.state["idx"], 0)
        self.assertEqual(view.state["page"], 1)
        self.assertEqual(len(self.page.dialogs), 1)
        view.close()

    def test_measurement_and_resize_recompute_pages(self):
        from epuby.ui.views.reader import DEFAULT_VIEWPORT, ReaderView

        view = ReaderView(self.ctx, self.book, lambda: None)
        self.assertEqual(view.viewport, DEFAULT_VIEWPORT)
        self.assertTrue(view.scroll_col.expand)
        self.assertEqual(view.scroll_col.scroll.value, "hidden")

        self._measure(view, 1800, viewport=600)
        self.assertEqual(view.viewport, 600)
        self.assertEqual(view.state["pages"], 3)
        self.assertEqual(view.page_counts[0], 3)
        self.assertEqual(view.page_label.value, "Seite 1 von 3")

        view._turn(1)
        self.assertEqual(view.state["page"], 1)
        self._measure(view, 1800, viewport=900)
        self.assertEqual(view.viewport, 900)
        self.assertEqual(view.state["pages"], 2)
        self.assertEqual(view.state["page"], 1)
        self.assertEqual(view.page_label.value, "Seite 2 von 2")
        view.close()

    def test_user_scroll_snaps_to_nearest_page_edge(self):
        import flet as ft

        from epuby.ui.views.reader import ReaderView

        view = ReaderView(self.ctx, self.book, lambda: None)
        self._measure(view, 1800, viewport=600)
        view._on_scroll(
            self._scroll_event(extent=1800, viewport=600, pixels=450, event_type=ft.ScrollType.END)
        )
        self.assertEqual(view.state["page"], 1)
        self.assertEqual(
            self.lib.repo.get_reading_position(self.book.id), {"chapter": 0, "page": 1}
        )
        view.close()

    def test_stale_scroll_end_during_programmatic_scroll_is_ignored(self):
        import flet as ft

        from epuby.ui.views.reader import ReaderView

        view = ReaderView(self.ctx, self.book, lambda: None)
        self._measure(view, 1800, viewport=600)
        view._turn(1)
        self.assertEqual(view.state["page"], 1)
        self.assertTrue(view._syncing)
        # Verspätetes Ende des alten Scrolls darf die neue Seite nicht zurücksetzen.
        view._on_scroll(
            self._scroll_event(extent=1800, viewport=600, pixels=0, event_type=ft.ScrollType.END)
        )
        self.assertEqual(view.state["page"], 1)
        view._syncing = False
        view._on_scroll(
            self._scroll_event(extent=1800, viewport=600, pixels=0, event_type=ft.ScrollType.END)
        )
        self.assertEqual(view.state["page"], 0)
        view.close()

    def test_partial_last_page_is_reachable_and_stays_selected(self):
        import flet as ft

        from epuby.ui.views.reader import ReaderView

        view = ReaderView(self.ctx, self.book, lambda: None)
        self._measure(view, 1201, viewport=600)
        self.assertEqual(view.state["pages"], 3)
        self.assertAlmostEqual(view.bottom_spacer.height, 599)
        view._turn(1)
        view._turn(1)
        self.assertEqual(view.state["page"], 2)
        self.assertTrue(view.page_next_btn.disabled)

        # Bei aufgefülltem Inhalt liegt die letzte Seite exakt bei page*viewport.
        view._on_scroll(
            self._scroll_event(extent=1800, viewport=600, pixels=1200, event_type=ft.ScrollType.END)
        )
        self.assertEqual(view.state["page"], 2)
        self.assertEqual(view.page_label.value, "Seite 3 von 3")
        self.assertEqual(
            self.lib.repo.get_reading_position(self.book.id), {"chapter": 0, "page": 2}
        )
        view.close()

    def test_page_turning_across_chapters_and_book_bounds(self):
        from epuby.ui.views.reader import ReaderView

        book = self._two_chapter_book()
        view = ReaderView(self.ctx, book, lambda: None)
        self._measure(view, 1800)  # Kapitel 0: 3 Seiten
        self.assertTrue(view.page_prev_btn.disabled)
        self.assertFalse(view.page_next_btn.disabled)

        heights = {0: 1800, 1: 1200}
        visited = [(view.state["idx"], view.state["page"])]
        while not view.page_next_btn.disabled:
            view.page_next_btn.on_click(None)
            if view._loading_chapter:
                self._measure(view, heights[view.state["idx"]])
            visited.append((view.state["idx"], view.state["page"]))
        self.assertEqual(visited, [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1)])
        self.assertEqual(self.lib.repo.get_reading_position(book.id), {"chapter": 1, "page": 1})
        view.page_next_btn.on_click(None)
        self.assertEqual((view.state["idx"], view.state["page"]), (1, 1))

        backwards = [(view.state["idx"], view.state["page"])]
        while not view.page_prev_btn.disabled:
            view.page_prev_btn.on_click(None)
            if view._loading_chapter:
                self._measure(view, heights[view.state["idx"]])
            backwards.append((view.state["idx"], view.state["page"]))
        self.assertEqual(backwards, list(reversed(visited)))
        self.assertEqual(self.lib.repo.get_reading_position(book.id), {"chapter": 0, "page": 0})
        view.page_prev_btn.on_click(None)
        self.assertEqual((view.state["idx"], view.state["page"]), (0, 0))
        view.close()

    def test_click_zones_turn_pages_and_stop_at_bounds(self):
        from epuby.ui.views.reader import CLICK_ZONE_WIDTH, ReaderView

        view = ReaderView(self.ctx, self.book, lambda: None)
        self.assertEqual(view.prev_zone_box.width, CLICK_ZONE_WIDTH)
        self.assertEqual(view.next_zone_box.width, CLICK_ZONE_WIDTH)
        self._measure(view, 1200)
        view.next_zone.on_tap(None)
        self.assertEqual(view.state["page"], 1)
        view.prev_zone.on_tap(None)
        self.assertEqual(view.state["page"], 0)
        view.prev_zone.on_tap(None)
        self.assertEqual(view.state["page"], 0)
        view.close()

    def test_page_turn_in_zen_mode(self):
        from epuby.ui.views.reader import ReaderView

        view = ReaderView(self.ctx, self.book, lambda: None)
        self._measure(view, 1200)
        view._enter_zen()
        view.next_zone.on_tap(None)
        self.assertTrue(view.state["zen"])
        self.assertEqual(view.state["page"], 1)
        self.assertEqual(self.lib.repo.get_reading_position(self.book.id)["page"], 1)
        view.close()

    def test_page_turn_waits_for_first_measurement(self):
        from epuby.ui.views.reader import ReaderView

        book = self._two_chapter_book()
        view = ReaderView(self.ctx, book, lambda: None)
        self.assertTrue(view._loading_chapter)
        view._turn(1)
        # Ohne Messung darf nicht blind ins nächste Kapitel gesprungen werden.
        self.assertEqual((view.state["idx"], view.state["page"]), (0, 0))
        self._measure(view, 1800)
        self.assertEqual(view.state["pages"], 3)
        view._turn(1)
        self.assertEqual(view.state["page"], 1)
        view.close()

    def test_chapter_change_ignores_stale_scroll_and_starts_on_first_page(self):
        import flet as ft

        from epuby.ui.views.reader import ReaderView

        book = self._two_chapter_book()
        view = ReaderView(self.ctx, book, lambda: None)
        self._measure(view, 1800)
        view._turn(1)
        view._turn(1)
        self.assertEqual(view.state["page"], 2)

        view._turn(1)  # Kapitelgrenze vorwärts -> Kapitel 1, Seite 0
        self.assertEqual((view.state["idx"], view.state["page"]), (1, 0))
        # Ein verspätetes Scroll-Ende des alten Kapitels darf die neue Position
        # nicht mitten ins Kapitel verschieben.
        view._on_scroll(
            self._scroll_event(extent=1800, viewport=600, pixels=1200, event_type=ft.ScrollType.END)
        )
        self.assertEqual((view.state["idx"], view.state["page"]), (1, 0))
        self._measure(view, 1800)
        self.assertEqual(view.state["pages"], 3)
        self.assertEqual(view.state["page"], 0)
        self.assertEqual(view.page_label.value, "Seite 1 von 3")
        view.close()

    def test_previous_unmeasured_chapter_lands_on_last_page(self):
        from epuby.ui.views.reader import ReaderView

        book = self._two_chapter_book()
        view = ReaderView(self.ctx, book, lambda: None)
        view._go(1, page=0, save=True)
        self.assertTrue(view._loading_chapter)
        self._measure(view, 1200)  # Kapitel 1: 2 Seiten
        view._turn(-1)
        self.assertEqual(view.state["idx"], 0)
        self.assertEqual(view.state["page"], 0)
        self._measure(view, 1800)  # Kapitel 0: 3 Seiten -> letzte Seite
        self.assertEqual(view.state["page"], 2)
        self.assertEqual(view.page_label.value, "Seite 3 von 3")
        self.assertEqual(self.lib.repo.get_reading_position(book.id), {"chapter": 0, "page": 2})
        view.close()

    def test_content_reflow_after_font_change_updates_pages_and_clamps(self):
        from epuby.ui.views.reader import ReaderView

        view = ReaderView(self.ctx, self.book, lambda: None)
        self._measure(view, 1800)
        view._turn(1)
        view._turn(1)
        self.assertEqual(view.state["page"], 2)
        view._change_font(2)
        self._measure(view, 900)  # größere Schrift -> weniger Text pro Seite
        self.assertEqual(view.state["pages"], 2)
        self.assertEqual(view.state["page"], 1)
        self.assertEqual(view.page_label.value, "Seite 2 von 2")
        self.assertAlmostEqual(view.bottom_spacer.height, 300)
        view.close()

    def test_keyboard_tooltips_mention_shortcuts(self):
        from epuby.ui.views.reader import ReaderView

        view = ReaderView(self.ctx, self.book, lambda: None)
        self.assertIn("Alt+Links", view.prev_btn.tooltip)
        self.assertIn("Alt+Rechts", view.next_btn.tooltip)
        self.assertIn("Bild auf", view.page_prev_btn.tooltip)
        self.assertIn("Bild ab", view.page_next_btn.tooltip)
        self.assertIn("F11", view.zen_btn.tooltip)
        self.assertIn("Strg+Plus", view.font_plus.tooltip)
        self.assertIn("Strg+Minus", view.font_minus.tooltip)
        self.assertIn("Strg+1", view.scheme_dd.tooltip)
        self.assertIn("Strg+Links", view.width_slider.tooltip)
        self.assertIn("Alt+Hoch", view.temp_slider.tooltip)
        view.close()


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

    def test_slogans_cover_all_seasons(self):
        from epuby.ui.components.splash import SEASONS, SLOGANS

        self.assertEqual(set(SLOGANS), set(SEASONS))
        self.assertTrue(all(isinstance(s, str) and s.strip() for s in SLOGANS.values()))

    def test_splash_shows_seasonal_slogan(self):
        import tempfile
        from datetime import date
        from pathlib import Path

        from epuby.ui.components.splash import SLOGANS, season_for_month, show_splash

        class StubPage:
            def __init__(self):
                self.overlay = []
                self.tasks = []

            def update(self):
                pass

            def run_task(self, handler, *args, **kwargs):
                handler(*args, **kwargs).close()

        with tempfile.TemporaryDirectory() as tmp:
            page = StubPage()
            show_splash(page, Path(tmp) / "assets", duration=0.01)
            season = season_for_month(date.today().month)
            self.assertIn(SLOGANS[season], _all_texts(page.overlay[0]))

    def test_set_app_icon_copies_and_sets_window_icon(self):
        import tempfile
        from pathlib import Path
        from types import SimpleNamespace

        from epuby.ui.components.splash import set_app_icon

        class StubPage:
            def __init__(self):
                self.window = SimpleNamespace(icon=None)

        with tempfile.TemporaryDirectory() as tmp:
            assets = Path(tmp) / "assets"
            page = StubPage()
            set_app_icon(page, assets)
            self.assertTrue((assets / "app" / "icon.png").exists())
            self.assertEqual(page.window.icon, "app/icon.png")


class SelectionBase(unittest.TestCase):
    """Gemeinsames Setup für Auswahl- und Gesten-Tests."""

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
                self.dialogs = []

            def show_dialog(self, dialog):
                self.dialogs.append(dialog)

            def pop_dialog(self):
                if self.dialogs:
                    self.dialogs.pop()

            def update(self):
                pass

            def run_task(self, handler, *args, **kwargs):
                coro = handler(*args, **kwargs)
                coro.close()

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
        self.now = 100.0
        self.ctx = AppContext(page=StubPage(), lib=self.lib, cfg=self.cfg)
        self.view = LibraryView(self.ctx, lambda b: None, clock=lambda: self.now)
        self.view.refresh()

    def tearDown(self):
        self.lib.close()
        self.tmp.cleanup()

    def _books(self):
        return {b.title: b for b in self.lib.books()}


class SelectionTest(SelectionBase):
    """Auswahl ohne Modus: Umrandung, Toolbar/Leiste, Filtererhalt, Prune."""

    def test_no_selection_mode_or_checkbox_and_only_grid_view(self):
        import flet as ft

        self.assertNotIn("select_mode", self.view.state)
        self.assertFalse(hasattr(self.view, "select_btn"))
        self.assertFalse(hasattr(self.view, "toggle_select_mode"))
        self.assertNotIn("grid", self.view.state)
        self.assertFalse(hasattr(self.view, "list_view"))
        self.assertFalse(hasattr(self.view, "view_btn"))
        self.assertFalse(hasattr(self.view, "toggle_view"))
        for item in self.view._items.values():
            self.assertIsInstance(item.control, ft.Card)
            self.assertFalse(any(isinstance(c, ft.Checkbox) for c in _all_controls(item.control)))

    def test_selection_bar_only_under_always_visible_toolbar(self):
        books = self._books()
        self.assertTrue(self.view.toolbar.visible is not False)
        self.assertFalse(self.view.selection_bar.visible)
        self.view._handle_primary(books["Alpha"])
        self.assertTrue(self.view.toolbar.visible)
        self.assertTrue(self.view.selection_bar.visible)
        self.assertEqual(self.view.selection_count.value, "1 ausgewählt")
        self.view.clear_selection()
        self.assertTrue(self.view.toolbar.visible)
        self.assertFalse(self.view.selection_bar.visible)
        self.assertEqual(self.view.selection_count.value, "0 ausgewählt")

    def test_selection_discarded_when_filter_changes_visible_count(self):
        books = self._books()
        self.view._handle_primary(books["Alpha"])
        self.view._set_filter("language", "en")  # sichtbar: Beta (3 → 1)
        self.assertEqual(self.view.state["selected"], set())
        self.assertIsNone(self.view.state["anchor_id"])
        self.assertFalse(self.view.selection_bar.visible)
        self.assertEqual(self.view.selection_count.value, "0 ausgewählt")

        self.view._set_filter("language", "")
        self.view._handle_primary(books["Alpha"])
        self.view._set_filter("author", "Müller, Anna")  # sichtbar: Alpha, Gamma (3 → 2)
        self.assertEqual(self.view.state["selected"], set())
        self.assertIsNone(self.view.state["anchor_id"])

    def test_selection_kept_when_sort_changes_visible_count(self):
        books = self._books()
        self.view._handle_primary(books["Alpha"])
        self.view._set_filter("sort", "author")
        self.assertEqual(self.view.state["selected"], {books["Alpha"].id})
        self.assertEqual(self.view.state["anchor_id"], books["Alpha"].id)
        self.assertTrue(self.view.selection_bar.visible)

    def test_selection_discarded_when_search_changes_visible_count(self):
        from types import SimpleNamespace
        from unittest import mock

        books = self._books()
        self.view._handle_primary(books["Alpha"])
        event = SimpleNamespace(control=SimpleNamespace(value="Beta"))
        with mock.patch("epuby.ui.views.library.importing.asyncio.sleep", new=mock.AsyncMock()):
            asyncio.run(self.view._on_search(event))  # sichtbar: Beta (3 → 1)
        self.assertEqual(self.view.state["selected"], set())
        self.assertIsNone(self.view.state["anchor_id"])
        self.assertFalse(self.view.selection_bar.visible)

    def test_select_all_visible_and_clear(self):
        self.view._set_filter("language", "en")
        self.view.select_all_visible()
        self.assertEqual(self.view.state["selected"], {self._books()["Beta"].id})
        self.assertIsNone(self.view.state["anchor_id"])
        self.view.clear_selection()
        self.assertEqual(self.view.state["selected"], set())

    def test_prune_removes_deleted_ids_and_anchor(self):
        from unittest import mock

        books = self._books()
        self.view._handle_primary(books["Alpha"])
        self.assertEqual(self.view.state["anchor_id"], books["Alpha"].id)
        self.lib.repo.delete_book(books["Alpha"].id)
        with mock.patch.object(
            self.lib.repo, "existing_book_ids", wraps=self.lib.repo.existing_book_ids
        ) as existing_book_ids:
            self.view.refresh()
        existing_book_ids.assert_called_once_with({books["Alpha"].id})
        self.assertNotIn(books["Alpha"].id, self.view.state["selected"])
        self.assertIsNone(self.view.state["anchor_id"])

    def test_refresh_reuses_cards_and_menus_across_search(self):
        before_controls = list(self.view.grid.controls)
        before_items = dict(self.view._items)
        self.view.refresh()
        self.assertEqual(list(self.view.grid.controls), before_controls)
        for book_id, item in before_items.items():
            self.assertIs(self.view._items[book_id], item)

        self.view.state["query"] = "Alpha"
        self.view.refresh()
        self.assertEqual(len(self.view._items), 1)
        self.assertIs(self.view.grid.controls[0], before_controls[0])

        self.view.state["query"] = ""
        self.view.refresh()
        self.assertEqual(list(self.view.grid.controls), before_controls)
        for book_id, item in before_items.items():
            self.assertIs(self.view._items[book_id], item)

    def test_refresh_rebuilds_only_changed_book_and_keeps_selection(self):
        books = self._books()
        alpha, beta = books["Alpha"], books["Beta"]
        self.view._handle_primary(alpha)
        before_controls = list(self.view.grid.controls)
        before_items = dict(self.view._items)
        self.lib.repo.update_book(alpha.id, title="Alpha neu")
        self.view.refresh()

        alpha_index = next(i for i, b in enumerate(self.view._shown_books()) if b.id == alpha.id)
        beta_index = next(i for i, b in enumerate(self.view._shown_books()) if b.id == beta.id)
        self.assertIsNot(self.view._items[alpha.id], before_items[alpha.id])
        self.assertIsNot(self.view.grid.controls[alpha_index], before_controls[alpha_index])
        self.assertIs(self.view._items[beta.id], before_items[beta.id])
        self.assertIs(self.view.grid.controls[beta_index], before_controls[beta_index])
        self.assertTrue(self.view._items[alpha.id].selected)
        self.assertIn("Alpha neu", _all_texts(self.view._items[alpha.id].control))

    def test_invalidate_cards_rebuilds_next_refresh(self):
        before = list(self.view.grid.controls)
        self.view.invalidate_cards()
        self.view.refresh()
        for old, new in zip(before, self.view.grid.controls, strict=True):
            self.assertIsNot(old, new)

    def test_single_click_selects_only_book_and_borders_it(self):
        import flet as ft

        from epuby.ui.theme import SEED

        books = self._books()
        alpha, beta = books["Alpha"], books["Beta"]
        self.view._handle_primary(alpha)
        self.view._handle_primary(beta)
        self.assertEqual(self.view.state["selected"], {beta.id})
        self.assertEqual(self.view.state["anchor_id"], beta.id)
        alpha_item = self.view._items[alpha.id]
        beta_item = self.view._items[beta.id]
        alpha_shape = alpha_item.control.shape
        beta_shape = beta_item.control.shape
        self.assertIsInstance(beta_shape, ft.RoundedRectangleBorder)
        self.assertEqual(alpha_shape.radius, beta_shape.radius)
        self.assertEqual(beta_shape.side.width, 2)
        self.assertEqual(beta_shape.side.color, SEED)
        self.assertEqual(alpha_shape.side.width, 0)

    def test_selection_bar_count_and_buttons(self):
        books = self._books()
        self.assertTrue(self.view.export_sel_btn.disabled)
        self.view._handle_primary(books["Alpha"])
        self.view._toggle_selection(books["Beta"])
        self.assertEqual(self.view.selection_count.value, "2 ausgewählt")
        self.assertFalse(self.view.export_sel_btn.disabled)
        self.assertFalse(self.view.edit_sel_btn.disabled)
        self.assertFalse(self.view.delete_sel_btn.disabled)
        self.view.clear_selection()
        self.assertTrue(self.view.delete_sel_btn.disabled)

    def test_toggle_updates_only_affected_item_without_rebuild(self):
        books = self._books()
        first, second = self.view.grid.controls[0], self.view.grid.controls[1]
        alpha = books["Alpha"]
        self.view._handle_primary(alpha)
        self.assertIs(self.view.grid.controls[0], first)
        self.assertIs(self.view.grid.controls[1], second)
        self.assertEqual(self.view.selection_count.value, "1 ausgewählt")
        self.assertTrue(self.view._items[alpha.id].selected)
        self.assertFalse(self.view._items[books["Beta"].id].selected)

        self.view.clear_selection()
        self.assertIs(self.view.grid.controls[0], first)
        self.assertFalse(self.view._items[alpha.id].selected)
        self.view.select_all_visible()
        self.assertIs(self.view.grid.controls[0], first)
        self.assertTrue(all(item.selected for item in self.view._items.values()))

    def test_selection_bulk_updates_are_batched(self):
        from unittest import mock

        books = self._books()
        beta = self.view._items[books["Beta"].id]
        with (
            mock.patch("epuby.ui.views.library.common._update") as view_update,
            mock.patch("epuby.ui.components.books._update") as item_update,
        ):
            self.view.select_all_visible()
            targets = [call.args[0] for call in view_update.call_args_list]
            self.assertEqual(targets, [self.view.grid, self.view.selection_bar])
            self.assertTrue(beta.selected)
            item_update.assert_not_called()
        with (
            mock.patch("epuby.ui.views.library.common._update") as view_update,
            mock.patch("epuby.ui.components.books._update") as item_update,
        ):
            self.view.clear_selection()
            targets = [call.args[0] for call in view_update.call_args_list]
            self.assertEqual(targets, [self.view.grid, self.view.selection_bar])
            self.assertFalse(beta.selected)
            item_update.assert_not_called()

    def test_bulk_selection_does_not_rebuild_or_resort(self):
        from unittest import mock

        ordered = list(self.view.grid.controls)
        with mock.patch.object(self.view, "refresh") as refresh:
            self.view.select_all_visible()
            refresh.assert_not_called()
            self.assertEqual(list(self.view.grid.controls), ordered)
            self.view.clear_selection()
            refresh.assert_not_called()
            self.assertEqual(list(self.view.grid.controls), ordered)

    def test_single_click_skips_redundant_control_patch(self):
        from unittest import mock

        books = self._books()
        alpha = self.view._items[books["Alpha"].id]
        with (
            mock.patch("epuby.ui.views.library.common._update") as view_update,
            mock.patch("epuby.ui.components.books._update") as item_update,
        ):
            self.view._handle_primary(books["Alpha"])
            item_update.assert_not_called()
            targets = [call.args[0] for call in view_update.call_args_list]
            self.assertEqual(targets, [alpha.control, self.view.selection_bar])
            self.assertEqual(
                [call.args[0] for call in view_update.call_args_list[1:]],
                [self.view.selection_bar],
            )
        # Erneuter Klick nach dem Doppelklick-Fenster ändert nichts.
        self.now += 1.0
        with (
            mock.patch("epuby.ui.views.library.common._update") as view_update,
            mock.patch("epuby.ui.components.books._update") as item_update,
        ):
            self.view._handle_primary(books["Alpha"])
            item_update.assert_not_called()
            view_update.assert_not_called()

    def test_secondary_tap_opens_menu_without_toggling_selection(self):
        from types import SimpleNamespace

        import flet as ft

        menu = self.view.grid.controls[0]
        gesture = menu.content
        self.assertIsInstance(gesture, ft.GestureDetector)
        books = self._books()
        alpha, beta = books["Alpha"], books["Beta"]
        self.view._handle_primary(alpha)
        selected = set(self.view.state["selected"])
        calls = []
        self.ctx.page.run_task = lambda handler, *args, **kwargs: calls.append(
            (handler, args, kwargs)
        )
        gesture.on_secondary_tap_up(SimpleNamespace(global_position=None))
        self.assertEqual(self.view.state["selected"], selected)
        self.assertEqual(self.view.state["anchor_id"], alpha.id)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][1:], ((), {"global_position": None}))

        self.now += 1.0
        gesture.on_tap(None)
        self.assertEqual(self.view.state["selected"], {alpha.id})
        self.assertTrue(self.view._items[alpha.id].selected)
        self.assertFalse(self.view._items[beta.id].selected)

    def test_menu_scope_follows_selection_without_rebuild(self):
        books = self._books()
        alpha, beta = books["Alpha"], books["Beta"]
        self.view._handle_primary(alpha)
        menu = self.view.grid.controls[0]
        _find_menu_item(menu, "Löschen …").on_click(None)
        self.assertIn("1 Buch löschen?", _all_texts(self.ctx.page.dialogs[-1]))
        self.ctx.page.pop_dialog()

        self.view._toggle_selection(beta)
        self.assertIs(self.view.grid.controls[0], menu)
        _find_menu_item(menu, "Löschen …").on_click(None)
        self.assertIn("2 Bücher löschen?", _all_texts(self.ctx.page.dialogs[-1]))
        self.ctx.page.pop_dialog()


class SelectionGestureTest(SelectionBase):
    """Mausgesten, Modifier-Tracker und Doppelklick headless (Task 3)."""

    def test_ctrl_click_toggles_and_sets_anchor(self):
        books = self._books()
        alpha, beta, gamma = books["Alpha"], books["Beta"], books["Gamma"]
        self.view._handle_primary(alpha)
        self.now += 1.0
        self.view.modifier_tracker.on_key_down(_key_event("Control"))
        self.assertTrue(self.view.modifiers.ctrl)
        self.view._handle_primary(beta)
        self.assertEqual(self.view.state["selected"], {alpha.id, beta.id})
        self.assertEqual(self.view.state["anchor_id"], beta.id)
        self.now += 1.0
        self.view._handle_primary(alpha)
        self.assertEqual(self.view.state["selected"], {beta.id})
        self.assertEqual(self.view.state["anchor_id"], alpha.id)
        self.assertFalse(self.view._items[alpha.id].selected)
        self.assertTrue(self.view._items[beta.id].selected)
        self.assertEqual(self.view.state["selected"] & {gamma.id}, set())
        self.view.modifier_tracker.on_key_up(_key_event("Control"))
        self.assertFalse(self.view.modifiers.ctrl)

    def test_shift_click_selects_visible_range_and_falls_back(self):
        books = self._books()
        alpha, beta, gamma = books["Alpha"], books["Beta"], books["Gamma"]
        self.view._handle_primary(alpha)
        self.now += 1.0
        self.view.modifier_tracker.on_key_down(_key_event("Shift"))
        self.view._handle_primary(gamma)
        self.assertEqual(self.view.state["selected"], {alpha.id, beta.id, gamma.id})
        self.assertEqual(self.view.state["anchor_id"], alpha.id)
        self.now += 1.0
        self.view._handle_primary(beta)
        self.assertEqual(self.view.state["selected"], {alpha.id, beta.id})

        # Filterwechsel verwirft Auswahl und Anker: Shift+Klick wählt nur das Buch.
        self.view._set_filter("language", "en")
        self.now += 1.0
        self.view._handle_primary(beta)
        self.view.modifier_tracker.on_key_up(_key_event("Shift"))
        self.view.modifier_tracker.on_key_down(_key_event("Shift"))
        self.now += 1.0
        self.view._handle_primary(beta)
        self.assertEqual(self.view.state["selected"], {beta.id})
        self.assertEqual(self.view.state["anchor_id"], beta.id)
        self.view.modifier_tracker.on_key_up(_key_event("Shift"))

    def test_shift_range_follows_current_filter_order(self):
        books = self._books()
        alpha, beta, gamma = books["Alpha"], books["Beta"], books["Gamma"]
        self.view._handle_primary(alpha)
        self.view._set_filter("language", "de")  # sichtbar: Alpha, Gamma
        self.assertEqual(self.view.state["selected"], set())
        self.now += 1.0
        self.view._handle_primary(alpha)
        self.view.modifier_tracker.on_key_down(_key_event("Shift"))
        self.view._handle_primary(gamma)
        self.assertEqual(self.view.state["selected"], {alpha.id, gamma.id})
        self.assertNotIn(beta.id, self.view.state["selected"])
        self.view.modifier_tracker.on_key_up(_key_event("Shift"))

    def test_double_click_opens_detail_without_delaying_single_click(self):
        books = self._books()
        alpha = books["Alpha"]
        opened = []
        self.view.on_open_detail = opened.append
        self.view._handle_primary(alpha)
        self.assertEqual(self.view.state["selected"], {alpha.id})
        self.assertEqual(opened, [])
        self.now += 0.2
        self.view._handle_primary(alpha)
        self.assertEqual([b.id for b in opened], [alpha.id])
        self.assertEqual(self.view.state["selected"], {alpha.id})
        # Nach dem Öffnen ist das Doppelklick-Fenster zurückgesetzt.
        self.now += 0.1
        self.view._handle_primary(alpha)
        self.assertEqual(len(opened), 1)

    def test_fast_clicks_on_different_books_are_single_clicks(self):
        books = self._books()
        alpha, beta = books["Alpha"], books["Beta"]
        opened = []
        self.view.on_open_detail = opened.append
        self.view._handle_primary(alpha)
        self.now += 0.1
        self.view._handle_primary(beta)
        self.assertEqual(opened, [])
        self.assertEqual(self.view.state["selected"], {beta.id})

    def test_modifier_clicks_never_open_detail(self):
        books = self._books()
        alpha = books["Alpha"]
        opened = []
        self.view.on_open_detail = opened.append
        self.view.modifier_tracker.on_key_down(_key_event("Control"))
        self.view._handle_primary(alpha)
        self.now += 0.1
        self.view._handle_primary(alpha)
        self.assertEqual(opened, [])
        self.assertEqual(self.view.state["selected"], set())
        self.view.modifier_tracker.on_key_up(_key_event("Control"))

        self.view.modifier_tracker.on_key_down(_key_event("Shift"))
        self.view._handle_primary(alpha)
        self.now += 0.2
        self.view._handle_primary(alpha)
        self.assertEqual(opened, [])
        self.view.modifier_tracker.on_key_up(_key_event("Shift"))

    def test_double_click_does_not_rebuild_or_repatch_items(self):
        from unittest import mock

        books = self._books()
        alpha = books["Alpha"]
        opened = []
        self.view.on_open_detail = opened.append
        self.view._handle_primary(alpha)
        with mock.patch("epuby.ui.views.library.common._update") as view_update:
            self.now += 0.2
            self.view._handle_primary(alpha)
            view_update.assert_not_called()
        self.assertEqual(len(opened), 1)

    def test_modifier_tracker_is_small_child_of_view_stack(self):
        import flet as ft

        tracker = self.view.modifier_tracker
        listener = tracker.control
        self.assertIsInstance(listener, ft.KeyboardListener)
        self.assertTrue(listener.autofocus)
        self.assertIsInstance(listener.content, ft.Container)
        self.assertEqual(listener.content.width, 1)
        self.assertEqual(listener.content.height, 1)
        self.assertIn(listener, self.view.content.content.controls)
        self.assertEqual(listener.on_key_repeat, None)

        tracker.on_key_down(_key_event("Control"))
        self.assertTrue(self.view.modifiers.ctrl)
        tracker.on_key_up(_key_event("Control"))
        self.assertFalse(self.view.modifiers.ctrl)
        tracker.on_key_down(_key_event("Shift"))
        tracker.on_key_down(_key_event("Alt"))
        self.assertTrue(self.view.modifiers.shift and self.view.modifiers.alt)
        tracker.reset()
        self.assertFalse(self.view.modifiers.shift or self.view.modifiers.alt)

    def test_page_keyboard_sync_reset_and_focus_lifecycle(self):
        import flet as ft

        books = self._books()
        alpha = books["Alpha"]
        tracker = self.view.modifier_tracker
        tracker.on_key_down(_key_event("Control"))
        self.assertTrue(self.view.modifiers.ctrl)
        self.view.on_keyboard(_key_event("Escape"))
        self.assertFalse(self.view.modifiers.ctrl)

        # Suchfokus setzt zurück und schützt vor Auswahländerung.
        tracker.on_key_down(_key_event("Control"))
        self.view.search.on_focus(None)
        self.assertFalse(self.view.modifiers.ctrl)
        self.view._handle_primary(alpha)
        selected = set(self.view.state["selected"])
        self.assertEqual(selected, {alpha.id})
        self.view.on_keyboard(_key_event("a", ctrl=True))
        self.assertEqual(self.view.state["selected"], selected)

        calls = []
        self.ctx.page.run_task = lambda handler, *args, **kwargs: calls.append(handler)
        self.view.search.on_blur(None)
        self.assertEqual(calls, [tracker.focus_async])

        # Offener Dialog setzt zurück und blockiert Kürzel.
        tracker.on_key_down(_key_event("Control"))
        self.ctx.page.dialogs.append(ft.AlertDialog(title=ft.Text("Offen")))
        self.view.on_keyboard(_key_event("a", ctrl=True))
        self.assertFalse(self.view.modifiers.ctrl)
        self.assertEqual(self.view.state["selected"], selected)
        self.ctx.page.pop_dialog()

    def test_detail_close_restores_keyboard_and_notifies(self):
        from epuby.ui.views.detail import open_detail

        alpha = self._books()["Alpha"]
        page = self.ctx.page
        page.on_keyboard_event = lambda e: None
        closed = []
        open_detail(self.ctx, alpha, lambda: None, on_closed=lambda: closed.append(True))
        dialog = page.dialogs[-1]
        dialog.data["esc"]()
        self.assertEqual(page.dialogs, [])
        self.assertEqual(closed, [True])
        self.assertIsNotNone(page.on_keyboard_event)

    def test_double_click_window_is_injectable_clock(self):
        books = self._books()
        beta = books["Beta"]
        opened = []
        self.view.on_open_detail = opened.append
        self.now = 50.0
        self.view._handle_primary(beta)
        self.now = 50.0 + 0.39
        self.view._handle_primary(beta)
        self.assertEqual(len(opened), 1)


class UiLibraryBase(unittest.TestCase):
    """Gemeinsames Setup: Archiv mit drei EPUBs, LibraryView und Stub-Page."""

    class StubPage:
        def __init__(self):
            self.services = []
            self.dialogs = []
            self.window = None
            self.on_keyboard_event = None
            self.tasks = []

        def show_dialog(self, dialog):
            self.dialogs.append(dialog)

        def pop_dialog(self):
            if self.dialogs:
                self.dialogs.pop()

        def update(self):
            pass

        def run_task(self, handler, *args, **kwargs):
            coro = handler(*args, **kwargs)
            self.tasks.append(coro)
            asyncio.run(coro)

    class StubPicker:
        def __init__(self, target):
            self.target = target
            self.calls = []

        async def get_directory_path(self, **kwargs):
            self.calls.append(("get_directory_path", kwargs))
            return str(self.target) if self.target else None

        async def save_file(self, **kwargs):
            self.calls.append(("save_file", kwargs))
            return str(self.target) if self.target else None

    def setUp(self):
        from epuby.core.config import Config
        from epuby.core.library import Library
        from epuby.ui.context import AppContext
        from epuby.ui.views.library import LibraryView
        from tests.test_epuby import make_epub

        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.archive = root / "archive"
        self.archive.mkdir()
        for i, title in enumerate(("Drachenbuch", "Ritterbuch", "Seefahrtbuch"), start=1):
            make_epub(self.archive / f"buch{i}.epub", title=title)
        self.cfg = Config(db_dir=root / "db", archive_dir=self.archive, export_dir=root / "exp")
        self.lib = Library(config=self.cfg)
        self.lib.sync()
        self.page = self.StubPage()
        self.ctx = AppContext(page=self.page, lib=self.lib, cfg=self.cfg)
        self.view = LibraryView(self.ctx, lambda b: None)
        self.view.refresh()

    def tearDown(self):
        self.lib.close()
        self.tmp.cleanup()

    def _snack_texts(self) -> list[str]:
        from flet import SnackBar

        return [d.content.value for d in self.page.dialogs if isinstance(d, SnackBar)]


class ExportUiTest(UiLibraryBase):
    """Detail-Vermerk, Massen-Export-Verdrahtung und Einzel-Export (Todo 10/13)."""

    def test_export_many_via_selection(self):
        books = self.lib.books()
        target_dir = Path(self.tmp.name) / "ziel"
        self.ctx.file_picker = self.StubPicker(target_dir)
        self.view.state["selected"] = {books[0].id, books[1].id}
        asyncio.run(self.view._export_selected(None))
        files = sorted(p.name for p in target_dir.iterdir())
        self.assertEqual(len(files), 2)
        self.assertIn("Drachenbuch - Autor, Test.epub", files)
        for b in books[:2]:
            self.assertNotEqual(self.lib.get(b.id).last_exported, "")
        self.assertIn("2 von 2 exportiert", self._snack_texts()[-1])
        self.assertIn("2 von 2 exportiert", self.view.status.value)

    def test_export_many_cancel_writes_nothing(self):
        self.ctx.file_picker = self.StubPicker(None)
        self.view.state["selected"] = {self.lib.books()[0].id}
        book_id = next(iter(self.view.state["selected"]))
        asyncio.run(self.view._export_selected(None))
        self.assertEqual(self._snack_texts(), [])
        self.assertFalse((Path(self.tmp.name) / "ziel").exists())
        self.assertEqual(self.lib.get(book_id).last_exported, "")

    def test_single_export_marks_timestamp(self):
        b = self.lib.books()[0]
        target = Path(self.tmp.name) / "einzeln.epub"
        self.ctx.file_picker = self.StubPicker(target)
        result = asyncio.run(self.ctx.export_book(b))
        self.assertEqual(result, str(target))
        self.assertNotEqual(self.lib.get(b.id).last_exported, "")
        self.assertNotEqual(b.last_exported, "")
        self.assertIn("Exportiert", self._snack_texts()[-1])

    def test_detail_shows_export_remark(self):
        import flet as ft

        from epuby.ui.views.detail import open_detail

        b = self.lib.books()[0]
        open_detail(self.ctx, b, lambda: None)
        texts = _all_texts(self.page.dialogs[-1])
        self.assertIn("Zuletzt exportiert", texts)
        self.assertIn("–", texts)

        self.lib.repo.mark_exported([b.id])
        open_detail(self.ctx, self.lib.get(b.id), lambda: None)
        texts = _all_texts(self.page.dialogs[-1])
        self.assertIn("Zuletzt exportiert", texts)
        self.assertTrue(any(re.fullmatch(r"\d{2}\.\d{2}\.\d{4} \d{2}:\d{2}", t) for t in texts))
        # Nur die leere Sammlungszeile zeigt noch „–“.
        self.assertEqual(texts.count("–"), 1)
        self.assertIsInstance(self.page.dialogs[-1], ft.AlertDialog)

    def test_format_exported(self):
        from epuby.ui.views.detail import format_exported

        self.assertEqual(format_exported(""), "–")
        self.assertEqual(format_exported("kein datum"), "kein datum")
        text = format_exported("2026-12-12 12:00:00")
        self.assertIn("2026", text)
        self.assertRegex(text, r"\d{2}\.\d{2}\.\d{4} \d{2}:\d{2}")


class DetailAuthorsTest(UiLibraryBase):
    """Autoren im Detail-Dialog: Semikolon trennt, Komma bleibt im Namen (Todo 20)."""

    def _open(self):
        from epuby.ui.views.detail import open_detail

        open_detail(self.ctx, self.lib.books()[0], lambda: None)
        return self.page.dialogs[-1]

    def _author_field(self, dialog):
        import flet as ft

        fields = [c for c in _all_controls(dialog) if isinstance(c, ft.TextField)]
        return next(f for f in fields if f.label.startswith("Autor"))

    def _save(self, dialog):
        import flet as ft

        button = next(
            c
            for c in _all_controls(dialog)
            if isinstance(c, ft.FilledButton) and c.content == "Speichern"
        )
        button.on_click(None)

    def test_parse_authors_keeps_comma(self):
        from epuby.ui.views.detail import format_authors, parse_authors

        self.assertEqual(parse_authors("Fanu, Sheridan le"), ["Fanu, Sheridan le"])
        self.assertEqual(
            parse_authors("Kang, Han; Fanu, Sheridan le"), ["Kang, Han", "Fanu, Sheridan le"]
        )
        self.assertEqual(parse_authors("  A ;; B ;  "), ["A", "B"])
        self.assertEqual(parse_authors(""), [])
        self.assertEqual(
            format_authors(["Fanu, Sheridan le", "Han Kang"]),
            "Fanu, Sheridan le; Han Kang",
        )
        self.assertEqual(format_authors([]), "")

    def test_dialog_roundtrip_keeps_comma_name(self):
        b = self.lib.books()[0]
        dialog = self._open()
        self.assertEqual(self._author_field(dialog).value, "Autor, Test")
        self._author_field(dialog).value = "Fanu, Sheridan le"
        self._save(dialog)
        self.assertEqual(self.lib.get(b.id).authors, ["Fanu, Sheridan le"])

        dialog = self._open()
        self.assertEqual(self._author_field(dialog).value, "Fanu, Sheridan le")
        self._author_field(dialog).value = "Kang, Han; Fanu, Sheridan le"
        self._save(dialog)
        self.assertEqual(self.lib.get(b.id).authors, ["Kang, Han", "Fanu, Sheridan le"])


class DetailFileInfoTest(UiLibraryBase):
    """Detailansicht zeigt Dateiname und Archivordner (Todo 21)."""

    def test_file_name_and_folder_visible(self):
        from epuby.ui.views.detail import open_detail

        b = self.lib.books()[0]
        open_detail(self.ctx, b, lambda: None)
        texts = _all_texts(self.page.dialogs[-1])
        self.assertIn("Datei", texts)
        self.assertIn(b.path.name, texts)
        self.assertIn("Ordner", texts)
        self.assertIn(str(b.path.parent), texts)


class FilterCountsUiTest(UiLibraryBase):
    """Facetten-Zähler in den Autor-/Sprachfiltern (Todo 16)."""

    def _labels(self, dropdown) -> dict[str, str]:
        return {o.key: o.text for o in dropdown.options}

    def test_initial_options_show_counts(self):
        authors = self._labels(self.view.author_dd)
        self.assertEqual(authors[""], "Alle (3)")
        self.assertEqual(authors["Autor, Test"], "Autor, Test (3)")
        langs = self._labels(self.view.lang_dd)
        self.assertEqual(langs[""], "Alle (3)")
        self.assertEqual(langs["DE"], "DE (3)")

    def test_counts_respect_other_filter(self):
        b = self.lib.books()[1]
        self.lib.repo.update_book(b.id, authors=["Kang, Han"], language="en")
        self.view.state["language"] = "EN"
        self.view.refresh_filters()
        authors = self._labels(self.view.author_dd)
        self.assertEqual(authors["Kang, Han"], "Kang, Han (1)")
        self.assertEqual(authors[""], "Alle (1)")
        self.assertNotIn("Autor, Test", authors)

        self.view.state["author"] = "Autor, Test"
        self.view.state["language"] = ""
        self.view.refresh_filters()
        langs = self._labels(self.view.lang_dd)
        self.assertEqual(langs["DE"], "DE (2)")
        self.assertEqual(langs[""], "Alle (2)")
        self.assertNotIn("EN", langs)

    def test_counts_follow_search_query(self):
        self.view.state["query"] = "seefahrt"
        self.view.refresh_filters()
        self.assertEqual(self._labels(self.view.author_dd)[""], "Alle (1)")
        self.assertEqual(self._labels(self.view.lang_dd)[""], "Alle (1)")

    def test_selected_value_stays_at_zero(self):
        self.view.author_dd.value = "Niemand"
        self.view.state["author"] = "Niemand"
        self.view.refresh_filters()
        authors = self._labels(self.view.author_dd)
        self.assertEqual(authors["Niemand"], "Niemand (0)")
        self.assertEqual(self.view.author_dd.value, "Niemand")
        self.assertEqual(self.view._shown_books(), [])


class LanguageGroupingUiTest(UiLibraryBase):
    """Sprachfilter fasst Varianten im Dropdown zusammen (Todo 15)."""

    def test_dropdown_groups_variants_and_sets_canonical_filter(self):
        for book, language in zip(self.lib.books(), ("de", "de-DE", "deu"), strict=True):
            self.lib.repo.update_book(book.id, language=language)

        self.view.refresh_filters()
        labels = {option.key: option.text for option in self.view.lang_dd.options}
        self.assertEqual(labels, {"": "Alle (3)", "DE": "DE (3)"})

        # Auswahl über das Dropdown setzt den Filterwert kanonisch.
        self.view.lang_dd.value = "DE"
        event = type("Event", (), {"control": self.view.lang_dd})()
        self.view.lang_dd.on_select(event)
        self.assertEqual(self.view.state["language"], "DE")
        self.assertEqual(len(self.view._shown_books()), 3)


class ImportUiTest(UiLibraryBase):
    """Import-Aktion: Picker, Kopieren, Dubletten, Teilausfall (Todo 14)."""

    def _source(self) -> Path:
        source = Path(self.tmp.name) / "import"
        source.mkdir()
        return source

    def test_picker_and_import(self):
        from tests.test_epuby import make_epub

        source = self._source()
        make_epub(source / "a.epub", title="Neues Buch")
        make_epub(source / "b.epub", title="Noch eins")
        self.ctx.file_picker = self.StubPicker(source)

        asyncio.run(self.view._import_clicked(None))

        self.assertEqual(len(self.ctx.file_picker.calls), 1)
        kind, kwargs = self.ctx.file_picker.calls[0]
        self.assertEqual(kind, "get_directory_path")
        self.assertIn("initial_directory", kwargs)
        self.assertEqual(self.lib.repo.count(), 5)
        self.assertEqual(len(list(source.iterdir())), 2)  # Quelle unverändert
        self.assertIn("2 importiert, 0 Dubletten", self._snack_texts()[-1])
        self.assertIn("2 importiert", self.view.status.value)
        self.assertFalse(self.view.import_btn.disabled)
        self.assertFalse(self.ctx.busy)
        self.assertEqual(self.ctx.busy_label, "")

    def test_import_rejected_while_other_operation_busy(self):
        source = self._source()
        (source / "a.epub").write_bytes(b"epub")
        self.ctx.file_picker = self.StubPicker(source)
        self.assertTrue(self.ctx.begin_operation("Wartung"))

        asyncio.run(self.view._import_clicked(None))

        self.assertEqual(self.ctx.file_picker.calls, [])
        self.assertEqual(self.lib.repo.count(), 3)
        self.assertTrue(self.ctx.busy)
        self.assertEqual(self.ctx.busy_label, "Wartung")
        self.assertIn("bereits eine Datenoperation", self._snack_texts()[-1])
        self.ctx.end_operation()
        self.assertFalse(self.ctx.busy)

    def test_import_releases_busy_flag_after_error(self):
        from unittest import mock

        source = self._source()
        (source / "a.epub").write_bytes(b"epub")
        self.ctx.file_picker = self.StubPicker(source)
        with mock.patch.object(self.lib, "import_books", side_effect=OSError("kaputt")):
            asyncio.run(self.view._import_clicked(None))
        self.assertFalse(self.ctx.busy)
        self.assertIn("Import fehlgeschlagen", self._snack_texts()[-1])

    def test_cancel_changes_nothing(self):
        self.ctx.file_picker = self.StubPicker(None)
        asyncio.run(self.view._import_clicked(None))
        self.assertEqual(self.lib.repo.count(), 3)
        self.assertEqual(self._snack_texts(), [])

    def test_duplicate_is_skipped(self):
        source = self._source()
        shutil.copy2(self.lib.books()[0].path, source / "kopie.epub")
        self.ctx.file_picker = self.StubPicker(source)

        asyncio.run(self.view._import_clicked(None))

        self.assertEqual(self.lib.repo.count(), 3)
        self.assertIn("0 importiert, 1 Dubletten", self._snack_texts()[-1])

    def test_broken_file_reported(self):
        from tests.test_epuby import make_epub

        source = self._source()
        make_epub(source / "gut.epub", title="Gutes Buch")
        (source / "kaputt.epub").write_bytes(b"kein epub")
        self.ctx.file_picker = self.StubPicker(source)

        asyncio.run(self.view._import_clicked(None))

        self.assertEqual(self.lib.repo.count(), 4)
        msg = self._snack_texts()[-1]
        self.assertIn("1 importiert", msg)
        self.assertIn("1 fehlgeschlagen: kaputt.epub", msg)

    def test_empty_folder(self):
        self.ctx.file_picker = self.StubPicker(self._source())
        asyncio.run(self.view._import_clicked(None))
        self.assertEqual(self.lib.repo.count(), 3)
        self.assertIn("Keine EPUB-Dateien", self._snack_texts()[-1])

    def test_result_dialog_lists_entries(self):
        from tests.test_epuby import make_epub

        source = self._source()
        make_epub(source / "a.epub", title="A")
        (source / "kaputt.epub").write_bytes(b"kein epub")
        self.ctx.file_picker = self.StubPicker(source)

        asyncio.run(self.view._import_clicked(None))

        dialog = self.page.dialogs[-1]
        texts = _all_texts(dialog)
        self.assertIn("Import abgeschlossen", texts)
        self.assertIn("a.epub", texts)
        self.assertIn("kaputt.epub", texts)

        self.view.on_keyboard(_key_event("Escape"))
        import flet as ft

        self.assertFalse(any(isinstance(d, ft.AlertDialog) for d in self.page.dialogs))

    def test_import_progress_ignores_escape(self):
        import flet as ft

        source = self._source()
        (source / "a.epub").write_bytes(b"epub")
        self.ctx.file_picker = self.StubPicker(source)
        seen = []

        def fake_import(source_path, hashes, on_progress):
            progress = self.page.dialogs[-1]
            self.assertEqual(progress.title.value, "Importiere EPUBs …")
            self.view.on_keyboard(_key_event("Escape"))
            seen.append((progress in self.page.dialogs, len(self.page.dialogs)))
            return {"imported": [], "duplicates": [], "failed": [], "entries": []}

        self.lib.import_books = fake_import
        asyncio.run(self.view._import_clicked(None))

        self.assertEqual(seen, [(True, 1)])
        alerts = [d for d in self.page.dialogs if isinstance(d, ft.AlertDialog)]
        self.assertEqual(len(alerts), 1)
        self.assertIn("Import abgeschlossen", _all_texts(alerts[0]))

    def test_save_log_writes_csv_via_picker(self):
        from tests.test_epuby import make_epub

        source = self._source()
        make_epub(source / "a.epub", title="A")
        self.ctx.file_picker = self.StubPicker(source)
        asyncio.run(self.view._import_clicked(None))
        dialog = self.page.dialogs[-1]
        button = _find_button(dialog, "Protokoll speichern …")

        csv_target = Path(self.tmp.name) / "protokoll.csv"
        self.ctx.file_picker = self.StubPicker(csv_target)
        asyncio.run(button.on_click(None))

        kind, kwargs = self.ctx.file_picker.calls[-1]
        self.assertEqual(kind, "save_file")
        self.assertRegex(kwargs["file_name"], r"import-\d{8}-\d{6}\.csv")
        data = kwargs["src_bytes"].decode("utf-8-sig")
        self.assertIn("Quelle;Status;Ziel;Grund", data)
        self.assertIn("a.epub", data)
        self.assertIn("importiert", data)
        self.assertIn("Protokoll gespeichert", self._snack_texts()[-1])


def _children(control):
    """Direkte Kind-Controls (content, title, controls, actions)."""
    import flet as ft

    for attr in ("content", "title"):
        child = getattr(control, attr, None)
        if isinstance(child, ft.Control):
            yield child
    for attr in ("controls", "actions"):
        for child in getattr(control, attr, None) or []:
            if isinstance(child, ft.Control):
                yield child


def _all_controls(control) -> list:
    controls = [control]
    for child in _children(control):
        controls.extend(_all_controls(child))
    return controls


def _find_button(dialog, label: str):
    for control in _all_controls(dialog):
        if (
            getattr(control, "content", None) == label
            and getattr(control, "on_click", None) is not None
        ):
            return control
    raise AssertionError(f"Button {label!r} nicht gefunden")


def _all_texts(control) -> list[str]:
    """Sammelt alle Text-Werte eines Control-Baums (für Dialog-Assertions)."""
    import flet as ft

    texts: list[str] = []
    if isinstance(control, ft.Text):
        texts.append(control.value)
    for child in _children(control):
        texts.extend(_all_texts(child))
    return texts


def _noop_keyboard(e):
    return None


def _key_event(key, **mods):
    """Fake-KeyboardEvent für Handler-Tests."""
    from types import SimpleNamespace

    return SimpleNamespace(
        key=key,
        ctrl=mods.get("ctrl", False),
        shift=mods.get("shift", False),
        alt=mods.get("alt", False),
        meta=mods.get("meta", False),
    )


class LibraryKeyboardShortcutTest(UiLibraryBase):
    """Tastenkürzel der Bibliothek/Verwaltung headless (Todo 28)."""

    def setUp(self):
        super().setUp()
        from types import SimpleNamespace

        self.page.window = SimpleNamespace(height=860)

    def test_search_focus_shortcut_and_focus_tracking(self):
        from unittest import mock

        focused = []

        async def fake_focus():
            focused.append(True)

        self.assertIsNotNone(self.view.search.on_focus)
        self.assertIsNotNone(self.view.search.on_blur)
        with mock.patch.object(self.view, "_focus_search_async", fake_focus):
            self.view.on_keyboard(_key_event("f", ctrl=True))
        self.assertEqual(focused, [True])

        self.view.search.on_focus(None)
        self.assertTrue(self.view._search_focused)
        with mock.patch.object(self.view, "_focus_search_async", fake_focus):
            self.view.on_keyboard(_key_event("F", ctrl=True))
        self.assertEqual(focused, [True, True])
        self.view.search.on_blur(None)
        self.assertFalse(self.view._search_focused)

    def test_search_focus_guard_protects_text_editing(self):
        picker = self.StubPicker(None)
        self.ctx.file_picker = picker
        self.view._on_search_focus()

        self.view.on_keyboard(_key_event("a", ctrl=True))
        self.assertEqual(self.view.state["selected"], set())

        self.view.on_keyboard(_key_event("Delete"))
        self.assertEqual(self.page.dialogs, [])

        self.view.on_keyboard(_key_event("i", ctrl=True))
        self.assertEqual(picker.calls, [])

    def test_select_all_and_escape_shortcuts(self):
        books = self.lib.books()
        self.view.on_keyboard(_key_event("a", ctrl=True))
        self.assertEqual(self.view.state["selected"], {b.id for b in books})
        self.assertTrue(self.view.toolbar.visible)
        self.assertTrue(self.view.selection_bar.visible)

        self.view.on_keyboard(_key_event("Escape"))
        self.assertEqual(self.view.state["selected"], set())
        self.assertFalse(self.view.selection_bar.visible)
        self.assertTrue(self.view.toolbar.visible)

        # Strg+Shift+A ist wirkungslos und ändert die Auswahl nicht.
        self.view.on_keyboard(_key_event("a", ctrl=True))
        selected = set(self.view.state["selected"])
        self.view.on_keyboard(_key_event("a", ctrl=True, shift=True))
        self.assertEqual(self.view.state["selected"], selected)
        self.assertTrue(self.view.selection_bar.visible)

    def test_removed_view_toggle_shortcut_is_noop(self):
        self.assertFalse(hasattr(self.view, "view_btn"))
        self.assertFalse(hasattr(self.view, "list_view"))
        self.assertFalse(hasattr(self.view, "toggle_view"))
        self.assertNotIn("grid", self.view.state)
        selected = set(self.view.state["selected"])
        self.view.on_keyboard(_key_event("l", ctrl=True, shift=True))
        self.assertEqual(self.view.state["selected"], selected)
        self.assertIsNot(self.view.grid.visible, False)

    def test_import_shortcut(self):
        picker = self.StubPicker(None)
        self.ctx.file_picker = picker
        self.view.on_keyboard(_key_event("i", ctrl=True))
        self.assertEqual(len(picker.calls), 1)
        self.assertEqual(picker.calls[0][0], "get_directory_path")

    def test_export_shortcut_and_empty_selection_noop(self):
        picker = self.StubPicker(None)
        self.ctx.file_picker = picker
        self.view.on_keyboard(_key_event("e", ctrl=True))
        self.assertEqual(picker.calls, [])

        book = self.lib.books()[0]
        self.view.state["selected"] = {book.id}
        self.view.on_keyboard(_key_event("e", ctrl=True))
        self.assertEqual(len(picker.calls), 1)
        self.assertEqual(picker.calls[0][0], "save_file")

    def test_delete_shortcut_with_and_without_selection(self):
        import flet as ft

        self.view.on_keyboard(_key_event("Delete"))
        self.assertEqual(self.page.dialogs, [])

        book = self.lib.books()[0]
        self.view.state["selected"] = {book.id}
        self.view.on_keyboard(_key_event("Delete"))
        self.assertIsInstance(self.page.dialogs[-1], ft.AlertDialog)
        self.assertIn("1 Buch löschen?", _all_texts(self.page.dialogs[-1]))

        self.page.pop_dialog()
        self.view.on_keyboard(_key_event("Backspace"))
        self.assertIsInstance(self.page.dialogs[-1], ft.AlertDialog)
        self.assertIn("1 Buch löschen?", _all_texts(self.page.dialogs[-1]))

    def test_enter_opens_detail_only_for_single_selection(self):
        opened = []
        self.view.on_open_detail = opened.append
        self.view.on_keyboard(_key_event("Enter"))
        self.assertEqual(opened, [])

        books = self.lib.books()
        self.view.state["selected"] = {books[0].id, books[1].id}
        self.view.on_keyboard(_key_event("Enter"))
        self.assertEqual(opened, [])

        self.view.state["selected"] = {books[0].id}
        self.view.on_keyboard(_key_event("Enter"))
        self.assertEqual([b.id for b in opened], [books[0].id])

    def test_dialog_guard_blocks_but_snackbar_does_not(self):
        import flet as ft

        picker = self.StubPicker(None)
        self.ctx.file_picker = picker
        self.page.dialogs.append(ft.AlertDialog(title=ft.Text("Offen")))

        self.view.on_keyboard(_key_event("a", ctrl=True))
        self.view.on_keyboard(_key_event("i", ctrl=True))
        self.view.on_keyboard(_key_event("l", ctrl=True, shift=True))
        self.assertEqual(self.view.state["selected"], set())
        self.assertEqual(picker.calls, [])

        self.page.dialogs[:] = [ft.SnackBar(ft.Text("Hinweis"))]
        self.view.on_keyboard(_key_event("a", ctrl=True))
        self.assertTrue(self.view.state["selected"])
        self.assertTrue(self.view.selection_bar.visible)
        self.view.on_keyboard(_key_event("Escape"))
        self.assertEqual(self.view.state["selected"], set())
        self.assertFalse(self.view.selection_bar.visible)

    def test_escape_closes_dialog_before_selection(self):
        import flet as ft

        self.view.on_keyboard(_key_event("a", ctrl=True))
        selected = set(self.view.state["selected"])
        self.assertTrue(selected)
        self.page.dialogs.append(ft.AlertDialog(title=ft.Text("Offen")))
        self.page.dialogs.append(ft.AlertDialog(title=ft.Text("Rückfrage")))

        self.view.on_keyboard(_key_event("Escape"))
        self.assertEqual(len(self.page.dialogs), 1)
        self.assertEqual(self.view.state["selected"], selected)

        self.view.on_keyboard(_key_event("Escape"))
        self.assertEqual(self.page.dialogs, [])
        self.assertEqual(self.view.state["selected"], selected)

        self.view.on_keyboard(_key_event("Escape"))
        self.assertEqual(self.view.state["selected"], set())

    def test_tooltips_and_help_mention_current_shortcuts(self):
        import flet as ft

        self.assertIn("Strg+I", self.view.import_btn.tooltip)
        self.assertFalse(hasattr(self.view, "select_btn"))
        self.assertFalse(hasattr(self.view, "view_btn"))
        self.assertIn("Strg+E", self.view.export_sel_btn.tooltip)
        self.assertIn("Entf", self.view.delete_sel_btn.tooltip)
        entry_buttons = [
            c
            for c in _all_controls(self.view.selection_bar)
            if isinstance(c, ft.TextButton) and c in (getattr(c, "content", None), c)
        ]
        tooltips = [getattr(c, "tooltip", "") or "" for c in _all_controls(self.view.selection_bar)]
        self.assertTrue(any("Strg+A" in t for t in tooltips))
        self.assertTrue(any("Esc" in t for t in tooltips))
        self.assertTrue(entry_buttons is not None)

    def test_ctrl_s_in_library_is_noop(self):
        book = self.lib.books()[0]
        self.view.state["selected"] = {book.id}
        self.view.on_keyboard(_key_event("s", ctrl=True))
        self.assertEqual(self.page.dialogs, [])
        self.assertEqual(self.view.state["selected"], {book.id})


class AuthorRenameUiTest(UiLibraryBase):
    """Dialog „Autor:innen-Namen vereinheitlichen“ (Todo 29)."""

    def _set_authors(self, mapping: dict[str, list[str]]) -> None:
        by_title = {b.title: b for b in self.lib.books()}
        for title, authors in mapping.items():
            self.lib.repo.update_book(by_title[title].id, authors=authors)

    def _open_and_select(self, source_name: str):
        self.view._open_author_rename(None)
        dialog = self.page.dialogs[-1]
        source = _find_dropdown(dialog, "Bisheriger Name")
        source.value = source_name
        source.on_select(None)
        target = _find_dropdown(dialog, "Zielname / Variante")
        return dialog, source, target

    def _choose_target(self, name: str) -> None:
        target = _find_dropdown(self.page.dialogs[-1], "Zielname / Variante")
        target.value = name
        target.on_select(None)

    def test_toolbar_entry_opens_dialog_with_source_choices(self):
        btn = self.view.author_rename_btn
        self.assertEqual(btn.tooltip, "Autor:innen-Namen vereinheitlichen …")
        btn.on_click(None)
        dialog = self.page.dialogs[-1]
        self.assertEqual(len(self.page.dialogs), 1)
        self.assertIn("Autor:innen-Namen vereinheitlichen", _all_texts(dialog))
        source = _find_dropdown(dialog, "Bisheriger Name")
        self.assertEqual([o.key for o in source.options], ["Autor, Test"])
        self.assertEqual(source.value, "")
        target = _find_dropdown(dialog, "Zielname / Variante")
        self.assertTrue(target.disabled)
        self.assertEqual(target.options, [])
        self.assertTrue(_find_button(dialog, "Umbenennen").disabled)

    def test_empty_library_shows_snack_only(self):
        import flet as ft

        for book in self.lib.books():
            self.lib.repo.delete_book(book.id)
        self.view._open_author_rename(None)
        self.assertEqual(self._snack_texts(), ["Keine Autor:innen in der Bibliothek"])
        self.assertFalse(any(isinstance(d, ft.AlertDialog) for d in self.page.dialogs))

    def test_variants_and_conversion_are_offered_sorted_and_unique(self):
        self._set_authors(
            {
                "Drachenbuch": ["Han Kang"],
                "Ritterbuch": ["Kang, Han"],
                "Seefahrtbuch": ["HAN KANG"],
            }
        )
        dialog, source, target = self._open_and_select("Han Kang")
        self.assertEqual([o.key for o in source.options], ["HAN KANG", "Han Kang", "Kang, Han"])
        self.assertFalse(target.disabled)
        self.assertEqual([o.key for o in target.options], ["HAN KANG", "Kang, Han"])
        self.assertEqual(target.value, "")
        texts = _all_texts(dialog)
        self.assertIn("Betroffene Bücher (1):", texts)
        self.assertIn("Drachenbuch", texts)
        self.assertNotIn("Ritterbuch", texts)
        self.assertTrue(_find_button(dialog, "Umbenennen").disabled)
        self._choose_target("Kang, Han")
        self.assertFalse(_find_button(dialog, "Umbenennen").disabled)

    def test_conversion_without_existing_variant(self):
        for book in self.lib.books():
            self.lib.repo.update_book(book.id, authors=["Han Kang"])
        _dialog, source, target = self._open_and_select("Han Kang")
        self.assertEqual([o.key for o in source.options], ["Han Kang"])
        self.assertEqual([o.key for o in target.options], ["Kang, Han"])
        self.assertFalse(target.disabled)

    def test_single_word_has_no_options_and_hint(self):
        for book in self.lib.books():
            self.lib.repo.update_book(book.id, authors=["Platon"])
        dialog, _source, target = self._open_and_select("Platon")
        self.assertTrue(target.disabled)
        self.assertEqual(target.options, [])
        self.assertTrue(any("Keine Variante" in t for t in _all_texts(dialog)))
        self.assertTrue(_find_button(dialog, "Umbenennen").disabled)

    def test_preview_lists_exact_matching_titles(self):
        self._set_authors(
            {
                "Drachenbuch": ["Han Kang"],
                "Ritterbuch": ["Kang, Han"],
                "Seefahrtbuch": ["Han Kang", "Müller, Anna"],
            }
        )
        dialog, _source, _target = self._open_and_select("Han Kang")
        texts = _all_texts(dialog)
        self.assertIn("Betroffene Bücher (2):", texts)
        self.assertIn("Drachenbuch", texts)
        self.assertIn("Seefahrtbuch", texts)
        self.assertNotIn("Ritterbuch", texts)
        self.assertIn("Han Kang; Müller, Anna", texts)

    def test_confirmation_cancel_keeps_data_and_dialog(self):
        import flet as ft

        self._set_authors({"Drachenbuch": ["Han Kang"]})
        _dialog, _source, _target = self._open_and_select("Han Kang")
        self._choose_target("Kang, Han")
        _find_button(self.page.dialogs[-1], "Umbenennen").on_click(None)
        self.assertEqual(len(self.page.dialogs), 2)
        confirm = self.page.dialogs[-1]
        self.assertIsInstance(confirm, ft.AlertDialog)
        texts = _all_texts(confirm)
        self.assertIn("1 Buch umbenennen?", texts)
        self.assertIn("„Han Kang“ → „Kang, Han“", texts)
        self.assertIn("nur die Datenbank", " ".join(texts))
        _find_button(confirm, "Abbrechen").on_click(None)
        self.assertEqual(len(self.page.dialogs), 1)
        self.assertTrue(any("Han Kang" == a for b in self.lib.books() for a in b.authors))
        self.assertEqual(self._snack_texts(), [])

    def test_confirmed_rename_updates_db_and_active_filter_follows(self):
        self._set_authors(
            {
                "Drachenbuch": ["Han Kang"],
                "Ritterbuch": ["Autor, Test"],
                "Seefahrtbuch": ["Autor, Test"],
            }
        )
        self.view.state["author"] = "Han Kang"
        self.view.author_dd.value = "Han Kang"
        self.view.refresh_filters()
        self.view.refresh()
        _dialog, _source, _target = self._open_and_select("Han Kang")
        self._choose_target("Kang, Han")
        _find_button(self.page.dialogs[-1], "Umbenennen").on_click(None)
        confirm = self.page.dialogs[-1]
        _find_button(confirm, "Umbenennen").on_click(None)

        self.assertEqual(len(self.page.dialogs), 1)  # nur Erfolgs-Snack
        self.assertIn("1 Buch umbenannt: „Han Kang“ → „Kang, Han“", self._snack_texts()[-1])
        renamed = self.lib.books(query="Drachenbuch")[0]
        self.assertEqual(renamed.authors, ["Kang, Han"])
        self.assertEqual(renamed.author_sort, "Kang, Han")
        self.assertEqual(self.view.state["author"], "Kang, Han")
        self.assertEqual(self.view.author_dd.value, "Kang, Han")
        option_keys = [o.key for o in self.view.author_dd.options]
        self.assertIn("Kang, Han", option_keys)
        self.assertNotIn("Han Kang", option_keys)
        self.assertEqual([b.title for b in self.view._shown_books()], ["Drachenbuch"])

    def test_error_keeps_rename_dialog_open_and_reports_failure(self):
        from unittest.mock import patch

        import flet as ft

        self._set_authors({"Drachenbuch": ["Han Kang"]})
        _dialog, _source, _target = self._open_and_select("Han Kang")
        self._choose_target("Kang, Han")
        _find_button(self.page.dialogs[-1], "Umbenennen").on_click(None)
        with patch.object(self.lib, "rename_author", side_effect=RuntimeError("kaputt")):
            _find_button(self.page.dialogs[-1], "Umbenennen").on_click(None)
        self.assertEqual(len(self.page.dialogs), 2)  # Dialog + Fehler-Snack
        self.assertIsInstance(self.page.dialogs[0], ft.AlertDialog)
        self.assertIn("Umbenennen fehlgeschlagen: kaputt", self._snack_texts()[-1])
        book = self.lib.books(query="Drachenbuch")[0]
        self.assertEqual(book.authors, ["Han Kang"])

    def test_cancel_in_rename_dialog_changes_nothing(self):
        self._set_authors({"Drachenbuch": ["Han Kang"]})
        dialog, _source, _target = self._open_and_select("Han Kang")
        self._choose_target("Kang, Han")
        _find_button(dialog, "Abbrechen").on_click(None)
        self.assertEqual(self.page.dialogs, [])
        self.assertEqual(self._snack_texts(), [])
        self.assertEqual(self.lib.books(query="Drachenbuch")[0].authors, ["Han Kang"])

    def test_esc_closes_confirmation_then_rename_dialog(self):
        import flet as ft

        self._set_authors({"Drachenbuch": ["Han Kang"]})
        dialog, _source, _target = self._open_and_select("Han Kang")
        self._choose_target("Kang, Han")
        _find_button(dialog, "Umbenennen").on_click(None)
        self.assertEqual(len(self.page.dialogs), 2)

        self.view.on_keyboard(_key_event("Escape"))
        self.assertEqual(len(self.page.dialogs), 1)
        self.assertIs(self.page.dialogs[0], dialog)
        self.assertTrue(any("Han Kang" == a for b in self.lib.books() for a in b.authors))

        self.view.on_keyboard(_key_event("Escape"))
        self.assertFalse(any(isinstance(d, ft.AlertDialog) for d in self.page.dialogs))
        self.assertTrue(any("Han Kang" == a for b in self.lib.books() for a in b.authors))
        self.assertEqual(self._snack_texts(), [])


class GroupWorkflowTest(UiLibraryBase):
    """Gruppen-Edit und Mehrfach-Löschen über die Auswahl-Leiste (Todo 10)."""

    def _fields(self):
        import flet as ft

        return [c for c in _all_controls(self.page.dialogs[-1]) if isinstance(c, ft.TextField)]

    def test_group_edit_prefill_only_when_uniform(self):
        books = self.lib.books()
        for b in books[:2]:
            self.lib.repo.update_book(b.id, series="Saga", tags=["abenteuer"])
        self.view.state["selected"] = {b.id for b in books[:2]}
        self.view._edit_selected(None)
        fields = self._fields()
        self.assertEqual(fields[0].value, "Saga")
        self.assertEqual(fields[1].value, "abenteuer")
        self.assertEqual(fields[2].value, "Autor, Test")

        # Drittes Buch weicht ab -> keine Vorbefüllung
        self.page.pop_dialog()
        self.view.state["selected"] = {b.id for b in books}
        self.view._edit_selected(None)
        fields = self._fields()
        self.assertEqual(fields[0].value, "")
        self.assertEqual(fields[1].value, "")
        self.assertEqual(fields[2].value, "Autor, Test")

        # Auch abweichende Autor:innen -> keine Vorbefüllung
        self.page.pop_dialog()
        self.lib.repo.update_book(books[2].id, authors=["Han Kang"])
        self.view._edit_selected(None)
        fields = self._fields()
        self.assertEqual(fields[2].value, "")

    def test_group_edit_adds_authors_by_default_without_duplicates(self):
        books = self.lib.books()
        self.lib.repo.update_book(books[0].id, authors=["Han Kang"], author_sort="Han Kang")
        self.view.state["selected"] = {b.id for b in books}
        self.view._edit_selected(None)
        dialog = self.page.dialogs[-1]
        self.assertIn("Metadaten bearbeiten (3 ausgewählt)", _all_texts(dialog))
        fields = self._fields()
        self.assertEqual(fields[2].value, "")
        fields[2].value = "Han Kang; Anna Müller"
        _find_button(dialog, "Übernehmen").on_click(None)

        self.assertEqual(len(self.page.dialogs), 1)  # kein Bestätigungsdialog
        self.assertIn("3 Bücher aktualisiert", self._snack_texts()[-1])
        by_title = {b.title: b for b in self.lib.books()}
        self.assertEqual(by_title["Drachenbuch"].authors, ["Han Kang", "Anna Müller"])
        self.assertEqual(by_title["Drachenbuch"].author_sort, "Han Kang")
        for title in ("Ritterbuch", "Seefahrtbuch"):
            self.assertEqual(by_title[title].authors, ["Autor, Test", "Han Kang", "Anna Müller"])
            self.assertEqual(by_title[title].author_sort, "Autor, Test")
        self.assertEqual(len(self.lib.books(query="Anna")), 3)
        option_keys = [o.key for o in self.view.author_dd.options]
        self.assertIn("Anna Müller", option_keys)
        self.assertIn("Han Kang", option_keys)

        # Erneutes Hinzufügen ist idempotent und zählt nicht als Änderung
        self.view.state["selected"] = {b.id for b in books}
        self.view._edit_selected(None)
        fields = self._fields()
        self.assertEqual(fields[2].value, "")
        fields[2].value = "Han Kang; Anna Müller"
        _find_button(self.page.dialogs[-1], "Übernehmen").on_click(None)
        self.assertIn("Keine Änderung", self._snack_texts()[-1])
        self.assertEqual(
            {b.title: b.authors for b in self.lib.books()},
            {
                "Drachenbuch": ["Han Kang", "Anna Müller"],
                "Ritterbuch": ["Autor, Test", "Han Kang", "Anna Müller"],
                "Seefahrtbuch": ["Autor, Test", "Han Kang", "Anna Müller"],
            },
        )

    def test_group_edit_replace_requires_warning_confirmation_and_cancel(self):
        books = self.lib.books()
        ids = [b.id for b in books]
        self.view.state["selected"] = set(ids)
        self.view._edit_selected(None)
        dialog = self.page.dialogs[-1]
        fields = self._fields()
        replace_cb = _find_checkbox(dialog, "Bestehende Autor:innen ersetzen")
        warning = next(
            c
            for c in _all_controls(dialog)
            if getattr(c, "value", None)
            and isinstance(getattr(c, "value", None), str)
            and "Achtung" in c.value
        )
        self.assertFalse(replace_cb.value)
        self.assertFalse(warning.visible)
        replace_cb.value = True
        replace_cb.on_change(None)
        self.assertTrue(warning.visible)
        fields[0].value = ""
        fields[1].value = ""
        fields[2].value = "Anna Müller"
        _find_button(dialog, "Übernehmen").on_click(None)

        self.assertEqual(len(self.page.dialogs), 2)
        confirm = self.page.dialogs[-1]
        texts = _all_texts(confirm)
        self.assertIn("Autor:innen ersetzen?", texts)
        self.assertIn("Anna Müller", texts)
        self.assertIn("3 Bücher", " ".join(texts))
        _find_button(confirm, "Abbrechen").on_click(None)
        self.assertEqual(len(self.page.dialogs), 1)  # Edit-Dialog bleibt offen
        self.assertEqual(self._snack_texts(), [])
        for book in self.lib.books():
            self.assertEqual(book.authors, ["Autor, Test"])

        # Erneut übernehmen und diesmal bestätigen
        _find_button(self.page.dialogs[-1], "Übernehmen").on_click(None)
        confirm = self.page.dialogs[-1]
        _find_button(confirm, "Ersetzen").on_click(None)
        self.assertEqual(len(self.page.dialogs), 1)  # nur Erfolgs-Snack
        self.assertIn("3 Bücher aktualisiert", self._snack_texts()[-1])
        for book in self.lib.books():
            self.assertEqual(book.authors, ["Anna Müller"])
            self.assertEqual(book.author_sort, "Anna Müller")
        self.assertEqual(len(self.lib.books(query="Anna")), 3)
        self.assertEqual(len(self.lib.books(author="Anna Müller")), 3)
        self.assertEqual(self.lib.repo.authors(), ["Anna Müller"])

    def test_group_edit_empty_authors_with_replace_option_does_nothing(self):
        books = self.lib.books()
        self.view.state["selected"] = {b.id for b in books}
        self.view._edit_selected(None)
        dialog = self.page.dialogs[-1]
        fields = self._fields()
        replace_cb = _find_checkbox(dialog, "Bestehende Autor:innen ersetzen")
        replace_cb.value = True
        replace_cb.on_change(None)
        fields[0].value = "Saga"
        fields[1].value = ""
        fields[2].value = "   "
        _find_button(dialog, "Übernehmen").on_click(None)
        self.assertEqual(len(self.page.dialogs), 1)  # keine Rückfrage
        for book in self.lib.books():
            self.assertEqual(book.series, "Saga")
            self.assertEqual(book.authors, ["Autor, Test"])
        self.assertIn("3 Bücher aktualisiert", self._snack_texts()[-1])

    def test_group_edit_add_authors_to_book_without_authors_sets_sort(self):
        books = self.lib.books()
        first = books[0]
        self.lib.repo.update_book(first.id, authors=[], author_sort="")
        self.view.state["selected"] = {first.id}
        self.view._edit_selected(None)
        fields = self._fields()
        self.assertEqual(fields[2].value, "")
        fields[2].value = "Anna Müller"
        _find_button(self.page.dialogs[-1], "Übernehmen").on_click(None)
        book = self.lib.get(first.id)
        self.assertEqual(book.authors, ["Anna Müller"])
        self.assertEqual(book.author_sort, "Anna Müller")
        self.assertIn("1 Buch aktualisiert", self._snack_texts()[-1])
        self.assertEqual(len(self.lib.books(query="Anna")), 1)
        self.assertIn("Anna Müller", [o.key for o in self.view.author_dd.options])

    def test_context_menu_group_edit_opens_metadata_dialog(self):
        books = self.lib.books()
        self.view.state["selected"] = {books[0].id, books[1].id}
        self.view.refresh()
        menu = self.view.grid.controls[1]
        _find_menu_item(menu, "Metadaten bearbeiten …").on_click(None)
        dialog = self.page.dialogs[-1]
        self.assertIn("Metadaten bearbeiten (2 ausgewählt)", _all_texts(dialog))

    def test_group_edit_applies_only_filled_fields(self):
        books = self.lib.books()
        ids = [b.id for b in books]
        for book_id in ids:
            self.lib.repo.update_book(book_id, series="Alt", tags=["alt"])
        self.view.state["selected"] = set(ids)
        self.view._edit_selected(None)
        fields = self._fields()
        fields[0].value = ""  # Serie bleibt unverändert
        fields[1].value = "urlaub, favorit"
        _find_button(self.page.dialogs[-1], "Übernehmen").on_click(None)

        for b in self.lib.books():
            self.assertEqual(b.series, "Alt")
            self.assertEqual(b.tags, ["urlaub", "favorit"])
        self.assertEqual(len(self.lib.books(query="urlaub")), 3)  # FTS sofort wirksam
        self.assertIn("3 Bücher aktualisiert", self._snack_texts()[-1])
        self.assertEqual(len(self.page.dialogs), 1)  # Dialog geschlossen, nur Snack

    def test_group_edit_empty_fields_is_noop(self):
        books = self.lib.books()
        for b in books:
            self.lib.repo.update_book(b.id, tags=["bleibt"])
        self.view.state["selected"] = {b.id for b in books}
        self.view._edit_selected(None)
        fields = self._fields()
        fields[0].value = "   "
        fields[1].value = ""
        _find_button(self.page.dialogs[-1], "Übernehmen").on_click(None)
        for b in self.lib.books():
            self.assertEqual(b.tags, ["bleibt"])
        self.assertIn("Keine Änderung", self._snack_texts()[-1])

    def test_multi_delete_confirm_moves_to_trash(self):
        books = self.lib.books()
        self.view.state["selected"] = {b.id for b in books}
        self.view._delete_selected(None)
        dialog = self.page.dialogs[-1]
        self.assertIn("3 Bücher löschen?", _all_texts(dialog))
        _find_button(dialog, "Löschen").on_click(None)

        self.assertEqual(self.lib.repo.count(), 0)
        self.assertEqual(self.view.state["selected"], set())
        trash_files = list((self.archive / ".trash").iterdir())
        self.assertEqual(len(trash_files), 3)
        self.assertEqual([p for p in self.archive.iterdir() if p.suffix == ".epub"], [])
        self.assertIn("3 Bücher gelöscht", self._snack_texts()[-1])
        self.assertEqual(len(self.page.dialogs), 1)  # nur der Snack

    def test_multi_delete_cancel_keeps_everything(self):
        books = self.lib.books()
        self.view.state["selected"] = {b.id for b in books}
        self.view._delete_selected(None)
        _find_button(self.page.dialogs[-1], "Abbrechen").on_click(None)
        self.assertEqual(self.lib.repo.count(), 3)
        self.assertEqual(len(self.view.state["selected"]), 3)
        self.assertEqual(self._snack_texts(), [])
        self.assertEqual(len([p for p in self.archive.iterdir() if p.suffix == ".epub"]), 3)


def _find_checkbox(control, label: str):
    import flet as ft

    for item in _all_controls(control):
        if isinstance(item, ft.Checkbox) and item.label == label:
            return item
    raise AssertionError(f"Checkbox {label!r} nicht gefunden")


def _find_dropdown(control, label: str):
    import flet as ft

    for item in _all_controls(control):
        if isinstance(item, ft.Dropdown) and item.label == label:
            return item
    raise AssertionError(f"Dropdown {label!r} nicht gefunden")


def _find_menu_item(menu, label: str):
    for item in menu.items:
        if item.content == label:
            return item
    raise AssertionError(f"Menüeintrag {label!r} nicht gefunden")


class ContextMenuTest(UiLibraryBase):
    """Rechtsklick-Menü, Scope-Regel und Internet-Suche (TODOs 11+12)."""

    def test_menu_items_and_search_url(self):
        import flet as ft

        from epuby.ui.components.context_menu import book_context_menu, search_url

        b = self.lib.books()[0]
        menu = book_context_menu(
            ft.Text("x"),
            b,
            on_export=lambda book: None,
            on_delete=lambda book: None,
            on_edit=lambda book: None,
        )
        self.assertIsInstance(menu, ft.ContextMenu)
        self.assertEqual(
            [item.content for item in menu.items],
            [
                "Exportieren …",
                "Löschen …",
                "Metadaten bearbeiten …",
                "Zu Sammlung hinzufügen …",
                "Internet-Suche: Titel",
                "Internet-Suche: Autor",
            ],
        )
        self.assertIsNone(menu.secondary_trigger)
        self.assertEqual(
            search_url("Der Drachenreiter"),
            "https://www.google.com/search?q=Der+Drachenreiter",
        )
        self.assertIn("M%C3%BCller", search_url("Müller, Anna"))

    def test_internet_search_opens_browser(self):
        from unittest.mock import patch

        from epuby.ui.components.context_menu import open_internet_search

        with patch("epuby.ui.components.context_menu.webbrowser.open") as opener:
            url = open_internet_search("Der Drachenreiter")
        opener.assert_called_once_with(url)
        self.assertIn("Der+Drachenreiter", url)

    def test_delete_scope_is_selection_when_book_selected(self):
        books = self.lib.books()
        self.view.state["selected"] = {books[0].id, books[1].id}
        self.view.refresh()
        menu = self.view.grid.controls[1]  # Ritterbuch gehört zur Auswahl
        _find_menu_item(menu, "Löschen …").on_click(None)
        self.assertIn("2 Bücher löschen?", _all_texts(self.page.dialogs[-1]))
        _find_button(self.page.dialogs[-1], "Abbrechen").on_click(None)
        self.assertEqual(self.lib.repo.count(), 3)

    def test_delete_scope_is_single_when_book_not_selected(self):
        books = self.lib.books()
        self.view.state["selected"] = {books[0].id}
        self.view.refresh()
        menu = self.view.grid.controls[1]  # Ritterbuch ist nicht ausgewählt
        _find_menu_item(menu, "Löschen …").on_click(None)
        self.assertIn("1 Buch löschen?", _all_texts(self.page.dialogs[-1]))
        _find_button(self.page.dialogs[-1], "Abbrechen").on_click(None)

    def test_edit_single_opens_detail(self):
        books = self.lib.books()
        opened = []
        self.view.on_open_detail = opened.append
        self.view.state["selected"] = {books[0].id}
        self.view.refresh()
        menu = self.view.grid.controls[1]
        _find_menu_item(menu, "Metadaten bearbeiten …").on_click(None)
        self.assertEqual([b.id for b in opened], [books[1].id])

    def test_edit_scope_opens_group_dialog_for_selection(self):
        books = self.lib.books()
        self.view.state["selected"] = {books[0].id, books[1].id}
        self.view.refresh()
        menu = self.view.grid.controls[0]
        _find_menu_item(menu, "Metadaten bearbeiten …").on_click(None)
        self.assertIn("Metadaten bearbeiten (2 ausgewählt)", _all_texts(self.page.dialogs[-1]))
        self.assertEqual(self.view.state["selected"], {books[0].id, books[1].id})
        self.page.pop_dialog()

    def test_delete_cleans_removed_id_and_handles(self):
        import flet as ft

        books = self.lib.books()
        deleted_id = books[0].id
        self.view.state["selected"] = {deleted_id, books[1].id}
        self.view.refresh()
        menu = self.view.grid.controls[0]
        _find_menu_item(menu, "Löschen …").on_click(None)
        _find_button(self.page.dialogs[-1], "Löschen").on_click(None)
        self.assertNotIn(deleted_id, self.view.state["selected"])
        self.assertNotIn(deleted_id, self.view._items)
        self.assertEqual(len(self.view.grid.controls), 1)
        self.assertTrue(all(isinstance(c, ft.ContextMenu) for c in self.view.grid.controls))

    def test_export_from_menu_uses_single_flow(self):
        books = self.lib.books()
        target = Path(self.tmp.name) / "einzeln.epub"
        self.ctx.file_picker = self.StubPicker(target)
        menu = self.view.grid.controls[0]
        result = _find_menu_item(menu, "Exportieren …").on_click(None)
        asyncio.run(result)
        self.assertNotEqual(self.lib.get(books[0].id).last_exported, "")
        self.assertIn("Exportiert", self._snack_texts()[-1])


class DetailReadWiringTest(UiLibraryBase):
    """Detail-Dialog reicht „Lesen“ an die App-Wiring weiter (Change improve-reader-comfort)."""

    def test_read_button_delegates_to_callback(self):
        from epuby.ui.views.detail import open_detail

        opened = []
        open_detail(self.ctx, self.lib.books()[0], lambda: None, on_read=opened.append)
        _find_button(self.page.dialogs[-1], "Lesen").on_click(None)
        self.assertEqual([b.id for b in opened], [self.lib.books()[0].id])
        self.assertEqual(self.page.dialogs, [])


class DetailKeyboardShortcutTest(UiLibraryBase):
    """Strg+S speichert im Detail-Dialog (Todo 28)."""

    def _open(self, on_changed=None, on_read=None):
        from epuby.ui.views.detail import open_detail

        book = self.lib.books()[0]
        open_detail(
            self.ctx,
            book,
            on_changed or (lambda: None),
            on_read=on_read,
        )
        return book, self.page.dialogs[-1]

    def _title_field(self, dialog):
        import flet as ft

        return next(
            c for c in _all_controls(dialog) if isinstance(c, ft.TextField) and c.label == "Titel"
        )

    def test_ctrl_s_saves_closes_and_restores_handler(self):
        import flet as ft

        prev = _noop_keyboard
        self.page.on_keyboard_event = prev
        changed = []
        book, dialog = self._open(on_changed=lambda: changed.append(True))
        handler = self.page.on_keyboard_event
        self.assertIsNotNone(handler)
        self.assertIsNot(handler, prev)
        save_btn = _find_button(dialog, "Speichern")
        self.assertIn("Strg+S", save_btn.tooltip)

        self._title_field(dialog).value = "Neuer Titel"
        handler(_key_event("s", ctrl=True))

        self.assertEqual(self.lib.get(book.id).title, "Neuer Titel")
        self.assertEqual(changed, [True])
        self.assertIs(self.page.on_keyboard_event, prev)
        self.assertFalse(any(isinstance(d, ft.AlertDialog) for d in self.page.dialogs))
        self.assertTrue(any(isinstance(d, ft.SnackBar) for d in self.page.dialogs))

    def test_ctrl_s_blocked_by_delete_confirmation(self):
        import flet as ft

        prev = _noop_keyboard
        self.page.on_keyboard_event = prev
        book, dialog = self._open()
        self._title_field(dialog).value = "Geändert"
        _find_button(dialog, "Löschen").on_click(None)
        confirm = self.page.dialogs[-1]
        self.assertIsInstance(confirm, ft.AlertDialog)
        self.assertIn("Buch löschen?", _all_texts(confirm))

        handler = self.page.on_keyboard_event
        handler(_key_event("s", ctrl=True))
        self.assertEqual(self.lib.get(book.id).title, book.title)
        self.assertEqual(len(self.page.dialogs), 2)
        self.assertIs(self.page.on_keyboard_event, handler)

        _find_button(confirm, "Abbrechen").on_click(None)
        handler(_key_event("s", ctrl=True))
        self.assertEqual(self.lib.get(book.id).title, "Geändert")
        self.assertIs(self.page.on_keyboard_event, prev)

    def test_back_and_read_restore_handler(self):
        prev = _noop_keyboard
        self.page.on_keyboard_event = prev
        _, dialog = self._open()
        self.assertIsNot(self.page.on_keyboard_event, prev)
        _find_button(dialog, "Zurück").on_click(None)
        self.assertEqual(self.page.dialogs, [])
        self.assertIs(self.page.on_keyboard_event, prev)

        seen = []
        book, dialog = self._open(
            on_read=lambda b: seen.append((b.id, self.page.on_keyboard_event)),
        )
        _find_button(dialog, "Lesen").on_click(None)
        self.assertEqual(seen, [(book.id, prev)])
        self.assertEqual(self.page.dialogs, [])

    def test_escape_closes_topmost_then_detail_and_restores_library_handler(self):
        import flet as ft

        from epuby.ui.app import build_library_keyboard_handler

        delegated = []
        prev = build_library_keyboard_handler(self.page, lambda: None, delegated.append)
        self.page.on_keyboard_event = prev
        changed = []
        book, dialog = self._open(on_changed=lambda: changed.append(True))
        self._title_field(dialog).value = "Nicht speichern"
        _find_button(dialog, "Löschen").on_click(None)
        self.assertEqual(len(self.page.dialogs), 2)
        self.assertIsNot(self.page.on_keyboard_event, prev)

        handler = self.page.on_keyboard_event
        handler(_key_event("Escape"))
        self.assertEqual(len(self.page.dialogs), 1)
        self.assertIs(self.page.dialogs[0], dialog)
        self.assertIs(self.page.on_keyboard_event, handler)
        self.assertEqual(self.lib.get(book.id).title, book.title)

        handler(_key_event("Escape"))
        self.assertEqual(self.page.dialogs, [])
        self.assertIs(self.page.on_keyboard_event, prev)
        self.assertEqual(self.lib.get(book.id).title, book.title)
        self.assertEqual(changed, [])

        self.page.on_keyboard_event(_key_event("a", ctrl=True))
        self.assertEqual(len(delegated), 1)
        self.assertTrue(any(isinstance(d, ft.SnackBar) for d in self.page.dialogs) is False)

    def test_delete_and_dismiss_restore_handler(self):
        prev = _noop_keyboard
        self.page.on_keyboard_event = prev
        book, dialog = self._open()
        _find_button(dialog, "Löschen").on_click(None)
        _find_button(self.page.dialogs[-1], "Löschen").on_click(None)
        self.assertIsNone(self.lib.get(book.id))
        self.assertIs(self.page.on_keyboard_event, prev)

        self.page.on_keyboard_event = prev
        _, dialog = self._open()
        self.assertIsNot(self.page.on_keyboard_event, prev)
        dialog.on_dismiss(None)
        self.assertIs(self.page.on_keyboard_event, prev)


class CollectionsUiTest(UiLibraryBase):
    """Sammlungen: Zuordnung, Verwaltung, Filter/Zähler und Detailanzeige (Todo 31)."""

    def _books_by_title(self):
        return {b.title: b for b in self.lib.books()}

    def _collection_labels(self) -> dict[str, str]:
        return {option.key: option.text for option in self.view.collection_dd.options}

    def _collection_row(self, dialog, name: str):
        import flet as ft

        matches = [
            control
            for control in _all_controls(dialog)
            if isinstance(control, ft.Row) and name in _all_texts(control)
        ]
        self.assertTrue(matches, f"Keine Zeile für {name!r} gefunden")
        return min(matches, key=lambda control: len(_all_controls(control)))

    def _row_button(self, dialog, name: str, label: str):
        for control in _all_controls(self._collection_row(dialog, name)):
            if (
                getattr(control, "content", None) == label
                and getattr(control, "on_click", None) is not None
            ):
                return control
        raise AssertionError(f"Button {label!r} in Zeile {name!r} nicht gefunden")

    def _open_assign_from_menu(self, index: int):
        menu = self.view.grid.controls[index]
        _find_menu_item(menu, "Zu Sammlung hinzufügen …").on_click(None)
        return self.page.dialogs[-1]

    def test_context_menu_assigns_whole_selection_and_keeps_selection(self):
        books = self.lib.books()
        cid = self.lib.repo.create_collection("Urlaub")
        before_files = {book.path: book.path.read_bytes() for book in books}
        self.view.state["selected"] = {books[0].id, books[1].id}
        self.view.refresh()
        self.view.refresh_filters()
        self.assertEqual(self._collection_labels()[str(cid)], "Urlaub (0)")

        dialog = self._open_assign_from_menu(0)
        self.assertIn("Zuordnung für 2 Bücher.", _all_texts(dialog))
        row_texts = _all_texts(self._collection_row(dialog, "Urlaub"))
        self.assertIn("nicht zugeordnet", row_texts)
        self.assertIn("0 Bücher", row_texts)
        self.assertFalse(self._row_button(dialog, "Urlaub", "Hinzufügen").disabled)
        self.assertTrue(self._row_button(dialog, "Urlaub", "Entfernen").disabled)

        self._row_button(dialog, "Urlaub", "Hinzufügen").on_click(None)
        self.assertEqual(self.lib.repo.collection_book_ids(cid), {books[0].id, books[1].id})
        row_texts = _all_texts(self._collection_row(dialog, "Urlaub"))
        self.assertIn("alle zugeordnet", row_texts)
        self.assertIn("2 Bücher", row_texts)
        self.assertTrue(self._row_button(dialog, "Urlaub", "Hinzufügen").disabled)
        self.assertFalse(self._row_button(dialog, "Urlaub", "Entfernen").disabled)
        self.assertEqual(self.view.state["selected"], {books[0].id, books[1].id})
        self.assertEqual(self._collection_labels()[str(cid)], "Urlaub (2)")
        self.assertEqual({path: path.read_bytes() for path in before_files}, before_files)

        _find_button(dialog, "Schließen").on_click(None)
        self.assertEqual(self.page.dialogs, [])
        self.assertEqual(self.view.state["selected"], {books[0].id, books[1].id})

    def test_context_menu_single_book_outside_selection(self):
        books = self.lib.books()
        cid = self.lib.repo.create_collection("Urlaub")
        self.view.state["selected"] = {books[0].id}
        self.view.refresh()
        dialog = self._open_assign_from_menu(1)  # Ritterbuch ist nicht ausgewählt
        self.assertIn("Zuordnung für 1 Buch.", _all_texts(dialog))
        self._row_button(dialog, "Urlaub", "Hinzufügen").on_click(None)
        self.assertEqual(self.lib.repo.collection_book_ids(cid), {books[1].id})
        self.assertEqual(self.view.state["selected"], {books[0].id})
        self.page.pop_dialog()

    def test_mixed_status_add_and_remove_updates_row(self):
        books = self.lib.books()
        cid = self.lib.repo.create_collection("Urlaub")
        self.lib.repo.add_books_to_collection(cid, [books[0].id, books[1].id])
        self.view._assign_collections(books)
        dialog = self.page.dialogs[-1]
        row_texts = _all_texts(self._collection_row(dialog, "Urlaub"))
        self.assertIn("teilweise zugeordnet", row_texts)
        self.assertIn("2 Bücher", row_texts)
        self.assertFalse(self._row_button(dialog, "Urlaub", "Hinzufügen").disabled)
        self.assertFalse(self._row_button(dialog, "Urlaub", "Entfernen").disabled)

        self._row_button(dialog, "Urlaub", "Entfernen").on_click(None)
        self.assertEqual(self.lib.repo.collection_book_ids(cid), set())
        row_texts = _all_texts(self._collection_row(dialog, "Urlaub"))
        self.assertIn("nicht zugeordnet", row_texts)
        self.assertIn("0 Bücher", row_texts)

        self._row_button(dialog, "Urlaub", "Hinzufügen").on_click(None)
        self.assertEqual(self.lib.repo.collection_book_ids(cid), {b.id for b in books})
        row_texts = _all_texts(self._collection_row(dialog, "Urlaub"))
        self.assertIn("alle zugeordnet", row_texts)
        self.assertIn("3 Bücher", row_texts)

    def test_assign_without_collections_shows_hint_and_changes_nothing(self):
        self.view._assign_collections(self.lib.books())
        dialog = self.page.dialogs[-1]
        texts = _all_texts(dialog)
        self.assertIn("Noch keine Sammlungen angelegt.", texts)
        self.assertTrue(any("Sammlungen verwalten …" in text for text in texts))
        self.assertFalse(
            any(
                getattr(control, "content", None) == "Hinzufügen"
                for control in _all_controls(dialog)
            )
        )
        _find_button(dialog, "Schließen").on_click(None)
        self.assertEqual(self.page.dialogs, [])
        self.assertEqual(self.lib.repo.list_collections(), [])

    def _assign_name_field(self, dialog):
        for control in _all_controls(dialog):
            if hasattr(control, "label") and control.label == "Neue Sammlung":
                return control
        raise AssertionError("Eingabefeld „Neue Sammlung“ nicht gefunden")

    def test_assign_dialog_creates_collection_for_selection(self):
        books = self.lib.books()
        before_files = {book.path: book.path.read_bytes() for book in books}
        self.view.state["selected"] = {books[0].id, books[1].id}
        self.view.refresh()
        dialog = self._open_assign_from_menu(0)
        field = self._assign_name_field(dialog)

        field.value = "  Urlaub  "
        _find_button(dialog, "Anlegen & hinzufügen").on_click(None)

        collections = self.lib.repo.list_collections()
        self.assertEqual([c["name"] for c in collections], ["Urlaub"])
        cid = collections[0]["id"]
        self.assertEqual(self.lib.repo.collection_book_ids(cid), {books[0].id, books[1].id})
        row_texts = _all_texts(self._collection_row(dialog, "Urlaub"))
        self.assertIn("alle zugeordnet", row_texts)
        self.assertIn("2 Bücher", row_texts)
        self.assertEqual(field.value, "")
        self.assertEqual(self._collection_labels()[str(cid)], "Urlaub (2)")
        self.assertEqual(self.view.state["selected"], {books[0].id, books[1].id})
        self.assertEqual({path: path.read_bytes() for path in before_files}, before_files)
        self.page.pop_dialog()

    def test_assign_dialog_rejects_empty_and_duplicate_names(self):
        cid = self.lib.repo.create_collection("Urlaub")
        dialog = self._open_assign_from_menu(0)
        field = self._assign_name_field(dialog)

        field.value = "   "
        _find_button(dialog, "Anlegen & hinzufügen").on_click(None)
        self.assertIn("darf nicht leer sein", " ".join(_all_texts(dialog)))
        self.assertEqual([c["name"] for c in self.lib.repo.list_collections()], ["Urlaub"])
        self.assertEqual(self.lib.repo.collection_book_ids(cid), set())

        field.value = "urlaub"
        _find_button(dialog, "Anlegen & hinzufügen").on_click(None)
        self.assertIn("existiert bereits", " ".join(_all_texts(dialog)))
        self.assertEqual(len(self.lib.repo.list_collections()), 1)
        self.assertEqual(self.lib.repo.collection_book_ids(cid), set())
        self.assertEqual(len(self.page.dialogs), 1)
        self.page.pop_dialog()

    def test_assign_dialog_creates_first_and_additional_collection(self):
        books = self.lib.books()
        self.view.state["selected"] = {b.id for b in books}
        self.view.refresh()
        dialog = self._open_assign_from_menu(0)
        self.assertIn("Noch keine Sammlungen angelegt.", _all_texts(dialog))
        field = self._assign_name_field(dialog)

        field.value = "Erste"
        _find_button(dialog, "Anlegen & hinzufügen").on_click(None)
        self.assertNotIn("Noch keine Sammlungen angelegt.", _all_texts(dialog))
        row_texts = _all_texts(self._collection_row(dialog, "Erste"))
        self.assertIn("alle zugeordnet", row_texts)
        self.assertIn("3 Bücher", row_texts)

        field.value = "Zweite"
        _find_button(dialog, "Anlegen & hinzufügen").on_click(None)
        self.assertIs(self.page.dialogs[-1], dialog)
        collections = {
            c["name"]: self.lib.repo.collection_book_ids(c["id"])
            for c in self.lib.repo.list_collections()
        }
        self.assertEqual(
            collections,
            {"Erste": {b.id for b in books}, "Zweite": {b.id for b in books}},
        )
        self.assertIn("alle zugeordnet", _all_texts(self._collection_row(dialog, "Zweite")))
        self.page.pop_dialog()

    def test_manage_create_validation_and_delete_keeps_books(self):
        self.view.collections_btn.on_click(None)
        dialog = self.page.dialogs[-1]
        self.assertIn("Sammlungen verwalten …", _all_texts(dialog))
        self.assertIn("Noch keine Sammlungen angelegt.", _all_texts(dialog))
        field = next(
            c for c in _all_controls(dialog) if hasattr(c, "label") and c.label == "Neue Sammlung"
        )

        field.value = "  Urlaub  "
        _find_button(dialog, "Anlegen").on_click(None)
        self.assertEqual([c["name"] for c in self.lib.repo.list_collections()], ["Urlaub"])
        self.assertIn("Urlaub", _all_texts(dialog))
        self.assertIn("0 Bücher", _all_texts(self._collection_row(dialog, "Urlaub")))
        self.assertEqual(field.value, "")

        field.value = "urlaub"
        _find_button(dialog, "Anlegen").on_click(None)
        self.assertIn("existiert bereits", " ".join(_all_texts(dialog)))
        self.assertEqual(len(self.lib.repo.list_collections()), 1)

        field.value = "   "
        _find_button(dialog, "Anlegen").on_click(None)
        self.assertIn("darf nicht leer sein", " ".join(_all_texts(dialog)))
        self.assertEqual(len(self.lib.repo.list_collections()), 1)

        # Bestand zuordnen und Dialog neu öffnen zeigt die Anzahl.
        books = self.lib.books()
        cid = self.lib.repo.list_collections()[0]["id"]
        self.lib.repo.add_books_to_collection(cid, [books[0].id, books[1].id])
        _find_button(dialog, "Schließen").on_click(None)
        self.view.collections_btn.on_click(None)
        dialog = self.page.dialogs[-1]
        self.assertIn("2 Bücher", _all_texts(self._collection_row(dialog, "Urlaub")))

        # Löschen abbrechen: alles bleibt.
        self._row_button(dialog, "Urlaub", "Löschen").on_click(None)
        confirm = self.page.dialogs[-1]
        texts = _all_texts(confirm)
        self.assertIn("Sammlung löschen?", texts)
        self.assertTrue(any("nur die Zuordnungen" in t for t in texts))
        self.assertTrue(any("keine Bücher" in t for t in texts))
        _find_button(confirm, "Abbrechen").on_click(None)
        self.assertEqual(len(self.page.dialogs), 1)
        self.assertEqual(len(self.lib.repo.list_collections()), 1)
        self.assertEqual(len(self.lib.repo.collection_book_ids(cid)), 2)

        # Löschen bestätigen: nur Sammlung/Zuordnungen weg, Bücher bleiben.
        self._row_button(dialog, "Urlaub", "Löschen").on_click(None)
        confirm = self.page.dialogs[-1]
        _find_button(confirm, "Löschen").on_click(None)
        self.assertEqual(len(self.page.dialogs), 1)
        self.assertEqual(self.lib.repo.list_collections(), [])
        self.assertIn("Noch keine Sammlungen angelegt.", _all_texts(dialog))
        self.assertEqual(self.lib.repo.count(), 3)
        self.assertEqual(self.lib.repo.collection_book_ids(cid), set())
        self.assertTrue(all(book.path.exists() for book in self.lib.books()))

    def test_manage_rename_validation_and_esc_nested(self):
        books = self.lib.books()
        cid = self.lib.repo.create_collection("Urlaub")
        self.lib.repo.create_collection("Lesekreis")
        self.lib.repo.add_books_to_collection(cid, [books[0].id])
        self.view._open_collections_dialog()
        dialog = self.page.dialogs[-1]

        self._row_button(dialog, "Urlaub", "Umbenennen").on_click(None)
        self.assertEqual(len(self.page.dialogs), 2)
        rename_dialog = self.page.dialogs[-1]
        name_field = next(
            c
            for c in _all_controls(rename_dialog)
            if hasattr(c, "label") and c.label == "Neuer Name"
        )
        self.assertEqual(name_field.value, "Urlaub")
        name_field.value = "lesekreis"
        _find_button(rename_dialog, "Umbenennen").on_click(None)
        self.assertEqual(len(self.page.dialogs), 2)
        self.assertIn("existiert bereits", " ".join(_all_texts(rename_dialog)))
        self.assertEqual(
            [c["name"] for c in self.lib.repo.list_collections()],
            ["Lesekreis", "Urlaub"],
        )

        name_field.value = "Sommer"
        _find_button(rename_dialog, "Umbenennen").on_click(None)
        self.assertEqual(len(self.page.dialogs), 1)
        self.assertEqual(
            [c["name"] for c in self.lib.repo.list_collections()],
            ["Lesekreis", "Sommer"],
        )
        self.assertEqual(self.lib.repo.collections_for_book(books[0].id), ["Sommer"])
        self.assertIn("1 Buch", _all_texts(self._collection_row(dialog, "Sommer")))

        # Esc schließt zuerst die Bestätigung, dann den Verwaltungsdialog.
        self._row_button(dialog, "Sommer", "Löschen").on_click(None)
        self.assertEqual(len(self.page.dialogs), 2)
        self.view.on_keyboard(_key_event("Escape"))
        self.assertEqual(len(self.page.dialogs), 1)
        self.assertIs(self.page.dialogs[0], dialog)
        self.assertEqual(
            [c["name"] for c in self.lib.repo.list_collections()],
            ["Lesekreis", "Sommer"],
        )
        self.view.on_keyboard(_key_event("Escape"))
        self.assertEqual(self.page.dialogs, [])

    def test_toolbar_collection_filter_counters_and_combinations(self):
        books = self.lib.books()
        c1 = self.lib.repo.create_collection("Urlaub")
        c2 = self.lib.repo.create_collection("Lesekreis")
        self.lib.repo.add_books_to_collection(c1, [books[0].id, books[1].id])
        self.lib.repo.add_books_to_collection(c2, [books[1].id])
        self.lib.repo.update_book(books[0].id, authors=["Müller, Anna"], language="de")
        self.lib.repo.update_book(books[1].id, authors=["Kang, Han"], language="en")
        self.lib.repo.update_book(books[2].id, authors=["Müller, Anna"], language="de")
        self.view.refresh_filters()
        self.view.refresh()

        labels = self._collection_labels()
        self.assertEqual(labels[""], "Alle (3)")
        self.assertEqual(labels[str(c1)], "Urlaub (2)")
        self.assertEqual(labels[str(c2)], "Lesekreis (1)")

        self.view._set_filter("collection", str(c1))
        self.assertEqual(
            [b.title for b in self.view._shown_books()],
            ["Drachenbuch", "Ritterbuch"],
        )
        # Sammlungszähler ignorieren den Sammlungsfilter selbst.
        labels = self._collection_labels()
        self.assertEqual(labels[""], "Alle (3)")
        self.assertEqual(labels[str(c1)], "Urlaub (2)")
        self.assertEqual(labels[str(c2)], "Lesekreis (1)")
        # Autor-/Sprachzähler berücksichtigen den Sammlungsfilter.
        authors = {o.key: o.text for o in self.view.author_dd.options}
        langs = {o.key: o.text for o in self.view.lang_dd.options}
        self.assertEqual(authors[""], "Alle (2)")
        self.assertEqual(authors["Müller, Anna"], "Müller, Anna (1)")
        self.assertEqual(authors["Kang, Han"], "Kang, Han (1)")
        self.assertEqual(langs[""], "Alle (2)")
        self.assertEqual(langs["DE"], "DE (1)")
        self.assertEqual(langs["EN"], "EN (1)")

        # Suche + Sammlung: Sammlungszähler folgen Suche, Liste filtert UND-verknüpft.
        self.view.state["query"] = "Seefahrt"
        self.view.refresh_filters()
        self.view.refresh()
        labels = self._collection_labels()
        self.assertEqual(labels[""], "Alle (1)")
        self.assertEqual(labels[str(c1)], "Urlaub (0)")
        self.assertEqual(labels[str(c2)], "Lesekreis (0)")
        self.assertEqual(self.view._shown_books(), [])

        # Zusätzlicher Autorfilter UND-verknüpft.
        self.view.state["query"] = ""
        self.view.state["author"] = "Müller, Anna"
        self.view.refresh_filters()
        self.view.refresh()
        self.assertEqual([b.title for b in self.view._shown_books()], ["Drachenbuch"])
        labels = self._collection_labels()
        self.assertEqual(labels[""], "Alle (2)")
        self.assertEqual(labels[str(c1)], "Urlaub (1)")
        self.assertEqual(labels[str(c2)], "Lesekreis (0)")
        langs = {o.key: o.text for o in self.view.lang_dd.options}
        self.assertEqual(langs["DE"], "DE (1)")
        self.assertEqual(langs[""], "Alle (1)")

        # Kein Treffer: gewählte Sammlung bleibt auf 0 ausgewählt.
        self.view.state["query"] = "Nichts"
        self.view.refresh_filters()
        self.view.refresh()
        self.assertEqual(self.view.state["collection"], str(c1))
        self.assertEqual(self.view.collection_dd.value, str(c1))
        labels = self._collection_labels()
        self.assertEqual(labels[str(c1)], "Urlaub (0)")
        self.assertEqual(labels[""], "Alle (0)")
        self.assertEqual(self.view._shown_books(), [])

    def test_active_collection_follows_rename_and_delete(self):
        books = self.lib.books()
        cid = self.lib.repo.create_collection("Urlaub")
        self.lib.repo.add_books_to_collection(cid, [books[0].id])
        self.view._set_filter("collection", str(cid))
        self.assertEqual([b.title for b in self.view._shown_books()], ["Drachenbuch"])

        self.view._open_collections_dialog()
        dialog = self.page.dialogs[-1]
        self._row_button(dialog, "Urlaub", "Umbenennen").on_click(None)
        rename_dialog = self.page.dialogs[-1]
        field = next(
            c
            for c in _all_controls(rename_dialog)
            if hasattr(c, "label") and c.label == "Neuer Name"
        )
        field.value = "Sommer"
        _find_button(rename_dialog, "Umbenennen").on_click(None)
        self.assertEqual(self.view.state["collection"], str(cid))
        self.assertEqual(self.view.collection_dd.value, str(cid))
        self.assertEqual(self._collection_labels()[str(cid)], "Sommer (1)")
        self.assertEqual([b.title for b in self.view._shown_books()], ["Drachenbuch"])

        self._row_button(dialog, "Sommer", "Löschen").on_click(None)
        confirm = self.page.dialogs[-1]
        _find_button(confirm, "Löschen").on_click(None)
        self.assertEqual(self.view.state["collection"], "")
        self.assertEqual(self.view.collection_dd.value, "")
        labels = self._collection_labels()
        self.assertEqual(labels, {"": "Alle (3)"})
        self.assertEqual(
            [b.title for b in self.view._shown_books()],
            ["Drachenbuch", "Ritterbuch", "Seefahrtbuch"],
        )
        _find_button(dialog, "Schließen").on_click(None)

    def test_assignment_update_refreshes_active_filter_and_keeps_selection(self):
        books = self.lib.books()
        cid = self.lib.repo.create_collection("Urlaub")
        self.lib.repo.add_books_to_collection(cid, [books[0].id])
        self.view._set_filter("collection", str(cid))
        self.assertEqual([b.title for b in self.view._shown_books()], ["Drachenbuch"])
        self.view.state["selected"] = {books[0].id}
        self.view.refresh()

        dialog = self._open_assign_from_menu(0)
        row_texts = _all_texts(self._collection_row(dialog, "Urlaub"))
        self.assertIn("alle zugeordnet", row_texts)
        self._row_button(dialog, "Urlaub", "Entfernen").on_click(None)

        self.assertEqual(self.lib.repo.collection_book_ids(cid), set())
        self.assertEqual(self.view.state["collection"], str(cid))
        self.assertEqual(self.view.collection_dd.value, str(cid))
        self.assertEqual(self._collection_labels()[str(cid)], "Urlaub (0)")
        self.assertEqual(self.view._shown_books(), [])
        self.assertEqual(self.view.state["selected"], {books[0].id})
        self.page.pop_dialog()

    def test_detail_shows_collections_or_dash(self):
        from epuby.ui.views.detail import open_detail

        books = self.lib.books()
        b = books[0]
        open_detail(self.ctx, b, lambda: None)
        dialog = self.page.dialogs[-1]
        texts = _all_texts(dialog)
        self.assertIn("Sammlungen", texts)
        self.assertIn("–", texts)
        _find_button(dialog, "Zurück").on_click(None)

        c1 = self.lib.repo.create_collection("Urlaub")
        c2 = self.lib.repo.create_collection("Lesekreis")
        self.lib.repo.add_books_to_collection(c1, [b.id])
        self.lib.repo.add_books_to_collection(c2, [b.id])
        open_detail(self.ctx, self.lib.get(b.id), lambda: None)
        texts = _all_texts(self.page.dialogs[-1])
        self.assertIn("Sammlungen", texts)
        self.assertIn("Lesekreis, Urlaub", texts)
        _find_button(self.page.dialogs[-1], "Zurück").on_click(None)


class AboutDialogTest(unittest.TestCase):
    """„Über epuby“-Dialog über Stub-Page (Todo 22)."""

    def setUp(self):
        from epuby.core.config import Config

        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.cfg = Config(
            db_dir=root / "db",
            archive_dir=root / "archiv",
            export_dir=root / "export",
        )

        class StubPage:
            def __init__(self):
                self.dialogs = []

            def show_dialog(self, dialog):
                self.dialogs.append(dialog)

            def pop_dialog(self):
                if self.dialogs:
                    self.dialogs.pop()

            def update(self):
                pass

        self.page = StubPage()

    def tearDown(self):
        self.tmp.cleanup()

    def _dialog(self):
        from epuby.ui.components.about import build_about_dialog

        dialog = build_about_dialog(self.cfg, self.page)
        self.page.show_dialog(dialog)
        return dialog

    def test_dialog_shows_version_and_paths(self):
        from epuby.core.version import app_version

        texts = _all_texts(self._dialog())
        self.assertIn("Über epuby", texts)
        self.assertIn(app_version(), texts)
        self.assertIn(str(self.cfg.db_dir), texts)
        self.assertIn(str(self.cfg.archive_dir), texts)
        self.assertIn("Apache 2.0", texts)

    def test_close_removes_dialog(self):
        dialog = self._dialog()
        _find_button(dialog, "Schließen").on_click(None)
        self.assertEqual(self.page.dialogs, [])

    def test_repository_link_opens_browser(self):
        from unittest import mock

        from epuby.ui.components.about import REPO_URL

        dialog = self._dialog()
        with mock.patch("epuby.ui.components.about.webbrowser.open") as opened:
            _find_button(dialog, REPO_URL).on_click(None)
        opened.assert_called_once_with(REPO_URL)

    def test_esc_closes_about_dialog_via_library_handler(self):
        from epuby.ui.app import build_library_keyboard_handler

        self._dialog()
        handler = build_library_keyboard_handler(self.page, lambda: None)
        handler(_key_event("Escape"))
        self.assertEqual(self.page.dialogs, [])


class MaintenanceDialogTest(UiLibraryBase):
    """Wartungsdialog headless: Vorschau, Bestätigung, Lauf und Bericht."""

    def _open(self, **kwargs):
        from epuby.ui.components.maintenance import open_maintenance_dialog

        self.changed = []
        dialog = open_maintenance_dialog(self.ctx, lambda: self.changed.append(True), **kwargs)
        self.assertIsNotNone(dialog)
        return dialog

    def _checkboxes(self, dialog):
        import flet as ft

        return [c for c in _all_controls(dialog) if isinstance(c, ft.Checkbox)]

    def _by_label(self, dialog):
        return {cb.label: cb for cb in self._checkboxes(dialog)}

    def _prepare_findings(self):
        book = self.lib.books()[0]
        waise = self.cfg.db_dir / "covers" / "waise.png"
        waise.write_bytes(b"12345")
        cache = self.cfg.db_dir / "reader" / "alter_cache"
        cache.mkdir(parents=True, exist_ok=True)
        (cache / "x.bin").write_bytes(b"123456")
        cover = self.cfg.db_dir / book.cover_src
        cover.unlink()
        trash = self.archive / ".trash"
        trash.mkdir(exist_ok=True)
        (trash / "alt.epub").write_bytes(b"abc")
        kaputt = self.archive / "kaputt.epub"
        kaputt.write_bytes(b"defekt")
        self.lib.repo.upsert_book({"title": "Fehlt", "file_path": "weg.epub", "cover_path": ""})
        from tests.test_epuby import make_epub

        make_epub(self.archive / "neu.epub", title="Neu")
        return book, cover, cache

    def test_clean_library_shows_ok_without_run_button(self):
        import flet as ft

        dialog = self._open()

        texts = _all_texts(dialog)
        self.assertIn("Wartung …", texts)
        self.assertTrue(any("in Ordnung" in t for t in texts))
        self.assertIsInstance(_find_button(dialog, "Schließen"), ft.TextButton)
        with self.assertRaises(AssertionError):
            _find_button(dialog, "Ausführen")
        self.assertEqual(self.page.dialogs, [dialog])

    def test_preview_lists_categories_and_safe_defaults(self):
        book, cover, cache = self._prepare_findings()

        dialog = self._open()

        boxes = self._by_label(dialog)
        texts = "\n".join([*_all_texts(dialog), *boxes])
        self.assertIn("Verwaiste Cover entfernen", texts)
        self.assertIn("Veraltete Reader-Caches entfernen", texts)
        self.assertIn("Fehlende Cover neu erzeugen", texts)
        self.assertIn("Abgleich zwischen Datenbank und Archiv", texts)
        self.assertIn("Papierkorb endgültig leeren", texts)
        self.assertIn("Defekte EPUBs in den Papierkorb verschieben", texts)
        self.assertIn("Fehlende Archivdatei: weg.epub", texts)
        self.assertIn("Unindiziertes EPUB: ", texts)
        self.assertIn("Defektes EPUB: kaputt.epub", texts)
        self.assertIn("File is not a zip file", texts)
        self.assertTrue(boxes["Verwaiste Cover entfernen"].value)
        self.assertTrue(boxes["Veraltete Reader-Caches entfernen"].value)
        self.assertTrue(boxes["Fehlende Cover neu erzeugen"].value)
        self.assertTrue(boxes["Abgleich zwischen Datenbank und Archiv"].value)
        self.assertFalse(boxes["Papierkorb endgültig leeren"].value)
        self.assertFalse(boxes["Defekte EPUBs in den Papierkorb verschieben"].value)
        self.assertFalse(_find_button(dialog, "Ausführen").disabled)
        # Vorschau hat nichts verändert.
        self.assertTrue((self.cfg.db_dir / "covers" / "waise.png").exists())
        self.assertTrue(cache.exists())
        self.assertFalse(cover.exists())

    def test_default_run_fixes_safe_items_and_keeps_trash_and_invalid(self):
        book, cover, cache = self._prepare_findings()
        kaputt = self.archive / "kaputt.epub"

        dialog = self._open()
        _find_button(dialog, "Ausführen").on_click(None)

        self.assertTrue(cover.exists())
        self.assertFalse((self.cfg.db_dir / "covers" / "waise.png").exists())
        self.assertFalse(cache.exists())
        self.assertTrue((self.archive / ".trash" / "alt.epub").exists())
        self.assertTrue(kaputt.exists())
        self.assertEqual(self.changed, [True])
        self.assertFalse(self.ctx.busy)
        texts = "\n".join(_all_texts(dialog))
        self.assertIn("Verwaiste Cover entfernt: 1", texts)
        self.assertIn("Veraltete Reader-Caches entfernt: 1", texts)
        self.assertIn("Fehlende Cover neu erzeugt: 1", texts)
        self.assertIn("Insgesamt freigegeben", texts)
        self.assertIsNotNone(dialog.data)
        self.assertNotEqual(dialog.data.get("esc", None), False)

    def test_trash_requires_extra_confirmation_and_cancel_changes_nothing(self):
        trash = self.archive / ".trash"
        trash.mkdir()
        old = trash / "alt.epub"
        old.write_bytes(b"12345")

        dialog = self._open()
        boxes = self._by_label(dialog)
        run_btn = _find_button(dialog, "Ausführen")
        for box in boxes.values():
            if box.value:
                box.value = False
                box.on_change(None)
        self.assertTrue(run_btn.disabled)

        boxes["Papierkorb endgültig leeren"].value = True
        boxes["Papierkorb endgültig leeren"].on_change(None)
        self.assertFalse(run_btn.disabled)
        run_btn.on_click(None)

        confirm = self.page.dialogs[-1]
        self.assertIsNot(confirm, dialog)
        self.assertIn("Wartung bestätigen", _all_texts(confirm))
        self.assertIn("endgültig", "\n".join(_all_texts(confirm)))
        _find_button(confirm, "Abbrechen").on_click(None)
        self.assertEqual(self.page.dialogs, [dialog])
        self.assertTrue(old.exists())
        self.assertFalse(self.ctx.busy)

        run_btn.on_click(None)
        confirm = self.page.dialogs[-1]
        _find_button(confirm, "Fortfahren").on_click(None)

        self.assertFalse(old.exists())
        self.assertTrue(trash.is_dir())
        self.assertEqual(self.page.dialogs, [dialog])
        self.assertFalse(self.ctx.busy)
        self.assertIn("Papierkorb geleert: 1 Dateien", "\n".join(_all_texts(dialog)))

    def test_invalid_epub_confirmation_moves_to_trash_and_removes_db_row(self):
        kaputt = self.archive / "kaputt.epub"
        kaputt.write_bytes(b"defekt")
        self.lib.repo.upsert_book({"title": "Kaputt", "file_path": "kaputt.epub", "cover_path": ""})

        dialog = self._open()
        boxes = self._by_label(dialog)
        for box in boxes.values():
            if box.value:
                box.value = False
                box.on_change(None)
        boxes["Defekte EPUBs in den Papierkorb verschieben"].value = True
        boxes["Defekte EPUBs in den Papierkorb verschieben"].on_change(None)
        _find_button(dialog, "Ausführen").on_click(None)

        confirm = self.page.dialogs[-1]
        self.assertIn("Defekte EPUBs", "\n".join(_all_texts(confirm)))
        _find_button(confirm, "Fortfahren").on_click(None)

        moved = self.archive / ".trash" / "kaputt.epub"
        self.assertFalse(kaputt.exists())
        self.assertEqual(moved.read_bytes(), b"defekt")
        self.assertIsNone(
            next(
                (r for r in self.lib.repo.all_books() if r["file_path"] == "kaputt.epub"),
                None,
            )
        )
        self.assertEqual(self.changed, [True])
        self.assertTrue(
            any(
                t.startswith("Defekte EPUBs in den Papierkorb verschoben: 1")
                for t in _all_texts(dialog)
            )
        )

    def test_busy_operation_blocks_open_and_start(self):
        cover = self.cfg.db_dir / "covers" / "waise.png"
        cover.write_bytes(b"123")
        self.assertTrue(self.ctx.begin_operation("Import"))
        from epuby.ui.components.maintenance import open_maintenance_dialog

        self.assertIsNone(open_maintenance_dialog(self.ctx))
        self.assertIn("bereits eine Datenoperation", self._snack_texts()[-1])
        self.ctx.end_operation()

        dialog = self._open()
        self.assertTrue(self.ctx.begin_operation("Import"))
        _find_button(dialog, "Ausführen").on_click(None)
        self.assertTrue(cover.exists())
        self.assertTrue(self.ctx.busy)
        self.assertEqual(self.ctx.busy_label, "Import")
        self.assertIn("bereits eine Datenoperation", self._snack_texts()[-1])
        self.ctx.end_operation()

    def test_run_error_is_reported_and_busy_flag_cleared(self):
        cover = self.cfg.db_dir / "covers" / "waise.png"
        cover.write_bytes(b"123")

        def failing_run(archive_dir, data_dir, options):
            raise RuntimeError("kaputt")

        dialog = self._open(run_fn=failing_run)
        _find_button(dialog, "Ausführen").on_click(None)

        self.assertTrue(cover.exists())
        self.assertFalse(self.ctx.busy)
        self.assertEqual(self.changed, [])
        texts = "\n".join(_all_texts(dialog))
        self.assertIn("Fehler (1):", texts)
        self.assertIn("Wartung fehlgeschlagen: kaputt", texts)

    def test_result_builder_and_options_helpers(self):
        from epuby.core.maintenance import (
            InvalidEpub,
            MaintenanceFile,
            MaintenanceResult,
            MaintenanceScan,
            MissingArchive,
            MissingCover,
        )
        from epuby.ui.components.maintenance import (
            available_categories,
            default_selection,
            format_size,
            needs_extra_confirmation,
            options_from_selection,
            result_lines,
        )

        scan = MaintenanceScan(
            orphan_covers=[MaintenanceFile("covers/x.png", Path("x"), 2000)],
            invalid_epubs=[InvalidEpub("kaputt.epub", Path("k"), 3, "zip")],
            missing_archive=[MissingArchive(1, "Titel", "weg.epub")],
            missing_covers=[MissingCover(2, "Titel 2", "b.epub", "covers/y.png")],
        )
        available = available_categories(scan)
        self.assertEqual(available, {"orphan_covers", "missing_covers", "sync", "trash_invalid"})
        defaults = default_selection(scan)
        self.assertTrue(defaults["orphan_covers"])
        self.assertTrue(defaults["missing_covers"])
        self.assertTrue(defaults["sync"])
        self.assertFalse(defaults["empty_trash"])
        self.assertFalse(defaults["trash_invalid"])
        options = options_from_selection(defaults)
        self.assertFalse(needs_extra_confirmation(options))
        options.trash_invalid = True
        self.assertTrue(needs_extra_confirmation(options))
        self.assertEqual(format_size(2000), "2 KB")
        self.assertEqual(format_size(2_000_000), "2.0 MB")

        result = MaintenanceResult(
            orphan_covers_removed=1,
            orphan_cover_bytes=2000,
            covers_repaired=2,
            sync={"added": 1, "updated": 0, "removed": 0, "unchanged": 3, "failed": 1},
            errors=["Cover für „X“ erzeugen fehlgeschlagen: b.epub (kaputt)"],
        )
        lines = result_lines(result)
        joined = "\n".join(lines)
        self.assertIn("Verwaiste Cover entfernt: 1 (2 KB)", joined)
        self.assertIn("Fehlende Cover neu erzeugt: 2", joined)
        self.assertIn("Abgleich: 1 neu", joined)
        self.assertIn("1 fehlgeschlagen", joined)
        self.assertIn("Insgesamt freigegeben: 2 KB", joined)


if __name__ == "__main__":
    unittest.main()
