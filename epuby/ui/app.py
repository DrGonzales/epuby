"""epuby-App: Fenster, Theme, AppBar und Verdrahtung der Views.

Start: `epuby` bzw. `python -m epuby`.
Hinweis: Metadaten-Änderungen werden nur in der DB gespeichert, nicht ins EPUB.
"""

from __future__ import annotations

import logging

import flet as ft

from epuby.core.config import load_config, migrate_legacy_data
from epuby.core.library import Book, Library
from epuby.ui.components.splash import show_splash
from epuby.ui.context import AppContext
from epuby.ui.theme import SEED
from epuby.ui.views.detail import open_detail
from epuby.ui.views.library import LibraryView
from epuby.ui.views.reader import open_reader

log = logging.getLogger(__name__)


def main(page: ft.Page) -> None:
    cfg = load_config()
    migration = migrate_legacy_data(cfg)

    page.title = "epuby"
    page.theme_mode = ft.ThemeMode.DARK
    page.theme = ft.Theme(color_scheme_seed=SEED)
    page.dark_theme = ft.Theme(color_scheme_seed=SEED)
    page.window.width = 1280
    page.window.height = 860
    page.window.min_width = 960
    page.window.min_height = 620
    page.padding = 0

    lib = Library(config=cfg)
    log.info("Archiv-Sync: %s", lib.sync())
    cfg.export_dir.mkdir(parents=True, exist_ok=True)
    ctx = AppContext(page=page, lib=lib, cfg=cfg)

    def on_changed() -> None:
        view.refresh_filters()
        view.refresh()

    def show_library() -> None:
        """Zurück aus dem Reader: Bibliothek samt Zustand wieder anzeigen."""
        page.appbar = library_appbar
        page.controls.clear()
        page.add(*library_controls)
        page.update()

    def show_detail(b: Book) -> None:
        open_detail(ctx, b, on_changed=on_changed, on_read=show_reader)

    def show_reader(b: Book) -> None:
        open_reader(ctx, b, on_close=show_library)

    view = LibraryView(ctx, show_detail, show_reader)
    library_controls = [view.toolbar_area, view.content, view.footer]

    def toggle_theme(e) -> None:
        dark = page.theme_mode == ft.ThemeMode.DARK
        page.theme_mode = ft.ThemeMode.LIGHT if dark else ft.ThemeMode.DARK
        theme_btn.icon = ft.Icons.DARK_MODE if dark else ft.Icons.LIGHT_MODE
        page.update()

    theme_btn = ft.IconButton(ft.Icons.LIGHT_MODE, tooltip="Light/Dark", on_click=toggle_theme)
    library_appbar = ft.AppBar(
        title=ft.Row(
            [
                ft.Icon(ft.Icons.AUTO_STORIES, color=SEED),
                ft.Text("epuby", size=22, weight=ft.FontWeight.BOLD),
                ft.Container(
                    content=ft.Text("M1 · SQLite", size=11),
                    bgcolor=ft.Colors.with_opacity(0.15, SEED),
                    padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                    border_radius=8,
                ),
            ],
            spacing=10,
        ),
        actions=[view.import_btn, view.select_btn, view.view_btn, theme_btn, ft.Container(width=8)],
        bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.ON_SURFACE),
    )
    page.appbar = library_appbar

    page.add(*library_controls)
    view.refresh()

    if migration["db_moved"] or migration["epubs_moved"]:
        ctx.snack(f"Bestehende Daten nach {cfg.db_dir.parent} migriert")

    show_splash(page, cfg.db_dir)


def run() -> None:
    """Startet das Desktop-Fenster (assets_dir für Cover- und Reader-Cache)."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    cfg = load_config()
    cfg.db_dir.mkdir(parents=True, exist_ok=True)
    ft.run(main, assets_dir=str(cfg.db_dir))
