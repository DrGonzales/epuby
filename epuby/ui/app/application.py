"""epuby-App: Fenster, Theme, AppBar und Verdrahtung der Views.

Start: `epuby` bzw. `python -m epuby`.
Hinweis: Metadaten-Änderungen werden nur in der DB gespeichert, nicht ins EPUB.
"""

from __future__ import annotations

import logging

import flet as ft

from epuby.core.config import load_config, migrate_legacy_data
from epuby.core.library import Book, Library
from epuby.ui.app.backup import BackupActions
from epuby.ui.app.keyboard import build_library_keyboard_handler
from epuby.ui.app.window import apply_window_size, build_window_event_handler
from epuby.ui.components.about import build_about_dialog, version_label
from epuby.ui.components.maintenance import open_maintenance_dialog
from epuby.ui.components.shortcuts import build_shortcuts_dialog
from epuby.ui.components.splash import set_app_icon, show_splash
from epuby.ui.context import AppContext
from epuby.ui.shortcuts import is_dialog_open
from epuby.ui.theme import SEED
from epuby.ui.views.detail import open_detail
from epuby.ui.views.library import LibraryView
from epuby.ui.views.reader import open_reader

log = logging.getLogger(__name__)


class EpubyApplication:
    """Verdrahtet Bibliothek, Detailansicht, Reader, Dialoge und AppBar."""

    def __init__(self, page: ft.Page) -> None:
        self.page = page
        self.cfg = load_config()
        self.migration = migrate_legacy_data(self.cfg)
        self._configure_page()
        self._configure_library()
        self._create_view()
        self._wire_actions()

    def _configure_page(self) -> None:
        page = self.page
        page.title = "epuby"
        page.theme_mode = ft.ThemeMode.DARK
        page.theme = ft.Theme(color_scheme_seed=SEED)
        page.dark_theme = ft.Theme(color_scheme_seed=SEED)
        page.padding = 0

    def _configure_library(self) -> None:
        cfg, page = self.cfg, self.page
        lib = Library(config=cfg)
        log.info("Archiv-Sync: %s", lib.sync())
        cfg.export_dir.mkdir(parents=True, exist_ok=True)
        ctx = AppContext(page=page, lib=lib, cfg=cfg)
        apply_window_size(page.window, ctx.lib.repo)
        page.window.on_event = build_window_event_handler(page.window, lambda: ctx.lib.repo)
        self.ctx = ctx

    def _create_view(self) -> None:
        self.view = LibraryView(self.ctx, self.show_detail)
        self.library_controls = [self.view.toolbar_area, self.view.content, self.view.footer]

    def _wire_actions(self) -> None:
        page, cfg, ctx, view = self.page, self.cfg, self.ctx, self.view
        self.backup = BackupActions(page, ctx, cfg, view, self.reload_library)
        self.backup_btn = self.backup.build_menu()
        self.theme_btn = ft.IconButton(
            ft.Icons.LIGHT_MODE, tooltip="Light/Dark", on_click=self.toggle_theme
        )
        self.maintenance_btn = ft.IconButton(
            ft.Icons.CLEANING_SERVICES,
            tooltip="Wartung …",
            on_click=self.show_maintenance,
        )
        self.shortcuts_btn = ft.IconButton(
            ft.Icons.KEYBOARD,
            tooltip="Tastenkürzel (F1)",
            on_click=self.show_shortcuts,
        )
        self.info_btn = ft.IconButton(
            ft.Icons.INFO_OUTLINE,
            tooltip="Über epuby",
            on_click=self.show_about,
        )
        self.library_appbar = self._build_library_appbar()
        page.appbar = self.library_appbar
        page.on_keyboard_event = build_library_keyboard_handler(
            page, self.show_shortcuts, view.on_keyboard
        )
        page.add(*self.library_controls)
        view.refresh()
        view.focus_modifiers()

        if self.migration["db_moved"] or self.migration["epubs_moved"]:
            ctx.snack(f"Bestehende Daten nach {cfg.db_dir.parent} migriert")

        set_app_icon(page, cfg.db_dir)
        show_splash(page, cfg.db_dir)

    def on_changed(self) -> None:
        self.view.reset_modifiers()
        self.view.refresh_filters()
        self.view.refresh()

    def show_library(self) -> None:
        """Zurück aus dem Reader: Bibliothek samt Zustand wieder anzeigen."""
        view, page = self.view, self.page
        view.reset_modifiers()
        page.appbar = self.library_appbar
        page.controls.clear()
        page.add(*self.library_controls)
        page.update()
        view.focus_modifiers()

    def show_detail(self, b: Book) -> None:
        view, ctx = self.view, self.ctx
        view.reset_modifiers()
        open_detail(
            ctx,
            b,
            on_changed=self.on_changed,
            on_read=self.show_reader,
            on_closed=view.focus_modifiers,
        )

    def show_reader(self, b: Book) -> None:
        self.view.reset_modifiers()
        open_reader(self.ctx, b, on_close=self.show_library)

    def reload_library(self) -> None:
        """Nach einem Restore: neue DB öffnen und die Ansicht auffrischen."""
        cfg, ctx, view = self.cfg, self.ctx, self.view
        fresh = Library(config=cfg)
        fresh.sync()
        ctx.lib = fresh
        view.lib = fresh
        view.total_covers = fresh.repo.covers_count()
        view.state["selected"].clear()
        view.state["anchor_id"] = None
        view.invalidate_cards()
        view.reset_modifiers()
        view.refresh_filters()
        view.refresh()

    def toggle_theme(self, e) -> None:
        page = self.page
        dark = page.theme_mode == ft.ThemeMode.DARK
        page.theme_mode = ft.ThemeMode.LIGHT if dark else ft.ThemeMode.DARK
        self.theme_btn.icon = ft.Icons.DARK_MODE if dark else ft.Icons.LIGHT_MODE
        page.update()

    def show_about(self, e=None) -> None:
        self.view.reset_modifiers()
        self.page.show_dialog(build_about_dialog(self.cfg, self.page))

    def show_maintenance(self, e=None) -> None:
        self.view.reset_modifiers()
        open_maintenance_dialog(self.ctx, on_changed=self.on_changed)

    def show_shortcuts(self, e=None) -> None:
        if not is_dialog_open(self.page):
            self.view.reset_modifiers()
            self.page.show_dialog(build_shortcuts_dialog(self.page))

    def _build_library_appbar(self) -> ft.AppBar:
        return ft.AppBar(
            title=ft.Row(
                [
                    ft.Icon(ft.Icons.AUTO_STORIES, color=SEED),
                    ft.Text("epuby", size=22, weight=ft.FontWeight.BOLD),
                    ft.Container(
                        content=ft.Text(version_label(), size=11),
                        bgcolor=ft.Colors.with_opacity(0.15, SEED),
                        padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                        border_radius=8,
                    ),
                ],
                spacing=10,
            ),
            actions=[
                self.view.import_btn,
                self.maintenance_btn,
                self.backup_btn,
                self.theme_btn,
                self.shortcuts_btn,
                self.info_btn,
                ft.Container(width=8),
            ],
            bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.ON_SURFACE),
        )


def main(page: ft.Page) -> None:
    EpubyApplication(page)
