"""epuby-App: Fenster, Theme, AppBar und Verdrahtung der Views.

Start: `epuby` bzw. `python -m epuby`.
Hinweis: Metadaten-Änderungen werden nur in der DB gespeichert, nicht ins EPUB.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
import sys
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

import flet as ft

from epuby.core.backup import BackupError, create_backup, inspect_backup, restore_backup
from epuby.core.config import load_config, migrate_legacy_data
from epuby.core.library import Book, Library
from epuby.core.runtime import restore_system_library_path
from epuby.core.window import (
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
    MIN_HEIGHT,
    MIN_WIDTH,
    load_window_size,
    save_window_size,
)
from epuby.ui.components.about import build_about_dialog, version_label
from epuby.ui.components.maintenance import open_maintenance_dialog
from epuby.ui.components.shortcuts import build_shortcuts_dialog
from epuby.ui.components.splash import set_app_icon, show_splash
from epuby.ui.context import AppContext
from epuby.ui.shortcuts import handle_dialog_escape, is_dialog_open, matches
from epuby.ui.theme import SEED
from epuby.ui.views.detail import open_detail
from epuby.ui.views.library import LibraryView
from epuby.ui.views.reader import open_reader

log = logging.getLogger(__name__)


def _format_size(size: int) -> str:
    if size >= 1_000_000:
        return f"{size / 1_000_000:.1f} MB"
    return f"{max(1, round(size / 1000))} KB"


def _format_backup_time(value: str) -> str:
    try:
        ts = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return value or "–"
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return ts.astimezone().strftime("%d.%m.%Y %H:%M")


def build_library_keyboard_handler(
    page: ft.Page,
    show_shortcuts: Callable[[], None],
    handle_view: Callable[[object], None] | None = None,
) -> Callable[[object], None]:
    """Bibliotheks-Handler: Dialog-Guard, F1-Hilfe und Delegation an die View."""

    def on_keyboard(e: object) -> None:
        if handle_dialog_escape(page, e):
            return
        if is_dialog_open(page):
            return
        if matches(e, "F1"):
            show_shortcuts()
            return
        if handle_view is not None:
            handle_view(e)

    return on_keyboard


def apply_window_size(window: object, repo: object) -> None:
    """Wendet die gespeicherte Größe (oder den Standard) samt Mindestmaß an."""
    try:
        width, height = load_window_size(repo)
    except Exception:
        log.exception("Fenstergröße konnte nicht geladen werden")
        width, height = DEFAULT_WIDTH, DEFAULT_HEIGHT
    window.width = width
    window.height = height
    window.min_width = MIN_WIDTH
    window.min_height = MIN_HEIGHT


def build_window_event_handler(
    window: object, get_repo: Callable[[], object]
) -> Callable[[object], None]:
    """Speichert Größenänderungen/Schließen, außer im Vollbild-/Minimiert-/Maximiertzustand."""

    def on_event(e: object) -> None:
        if getattr(e, "type", None) not in (
            ft.WindowEventType.RESIZED,
            ft.WindowEventType.CLOSE,
        ):
            return
        try:
            if (
                bool(getattr(window, "full_screen", False))
                or bool(getattr(window, "minimized", False))
                or bool(getattr(window, "maximized", False))
            ):
                return
            save_window_size(
                get_repo(),
                getattr(window, "width", None),
                getattr(window, "height", None),
            )
        except Exception:
            log.exception("Fenstergröße konnte nicht gespeichert werden")

    return on_event


def main(page: ft.Page) -> None:
    cfg = load_config()
    migration = migrate_legacy_data(cfg)

    page.title = "epuby"
    page.theme_mode = ft.ThemeMode.DARK
    page.theme = ft.Theme(color_scheme_seed=SEED)
    page.dark_theme = ft.Theme(color_scheme_seed=SEED)
    page.padding = 0

    lib = Library(config=cfg)
    log.info("Archiv-Sync: %s", lib.sync())
    cfg.export_dir.mkdir(parents=True, exist_ok=True)
    ctx = AppContext(page=page, lib=lib, cfg=cfg)
    apply_window_size(page.window, ctx.lib.repo)
    page.window.on_event = build_window_event_handler(page.window, lambda: ctx.lib.repo)

    def on_changed() -> None:
        view.reset_modifiers()
        view.refresh_filters()
        view.refresh()

    def show_library() -> None:
        """Zurück aus dem Reader: Bibliothek samt Zustand wieder anzeigen."""
        view.reset_modifiers()
        page.appbar = library_appbar
        page.controls.clear()
        page.add(*library_controls)
        page.update()
        view.focus_modifiers()

    def show_detail(b: Book) -> None:
        view.reset_modifiers()
        open_detail(
            ctx,
            b,
            on_changed=on_changed,
            on_read=show_reader,
            on_closed=view.focus_modifiers,
        )

    def show_reader(b: Book) -> None:
        view.reset_modifiers()
        open_reader(ctx, b, on_close=show_library)

    view = LibraryView(ctx, show_detail)
    library_controls = [view.toolbar_area, view.content, view.footer]

    def reload_library() -> None:
        """Nach einem Restore: neue DB öffnen und die Ansicht auffrischen."""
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

    async def backup_clicked(e) -> None:
        view.reset_modifiers()
        if not ctx.begin_operation("Sicherung"):
            ctx.snack("Es läuft bereits eine Datenoperation – bitte warten.")
            return
        try:
            target = await ctx.file_picker.save_file(
                dialog_title="Sicherung speichern unter …",
                file_name=f"epuby-backup-{datetime.now():%Y%m%d-%H%M%S}.zip",
                initial_directory=str(cfg.export_dir),
                allowed_extensions=["zip"],
            )
            if not target:
                return
            try:
                result = await asyncio.to_thread(create_backup, cfg, Path(target))
            except Exception as exc:
                log.exception("Sicherung fehlgeschlagen")
                ctx.snack(f"Sicherung fehlgeschlagen: {exc}")
                return
            size = _format_size(result["size"])
            ctx.snack(
                f"Sicherung erstellt: {result['path'].name} ({result['books']} Bücher, {size})"
            )
        finally:
            ctx.end_operation()

    async def restore_clicked(e) -> None:
        view.reset_modifiers()
        if not ctx.begin_operation("Wiederherstellung"):
            ctx.snack("Es läuft bereits eine Datenoperation – bitte warten.")
            return
        keep_busy = False
        try:
            picked = await ctx.file_picker.pick_files(
                dialog_title="Sicherung auswählen …",
                initial_directory=str(cfg.export_dir),
                allowed_extensions=["zip"],
                allow_multiple=False,
            )
            if not picked or not picked[0].path:
                return
            source = Path(picked[0].path)
            try:
                manifest = await asyncio.to_thread(inspect_backup, source)
            except Exception as exc:
                log.error("Sicherung nicht lesbar: %s", exc)
                ctx.snack(f"Keine gültige Sicherung: {exc}")
                return

            def confirm(e2) -> None:
                page.pop_dialog()
                page.run_task(do_restore, source)

            def cancel(e2) -> None:
                ctx.end_operation()
                page.pop_dialog()

            dialog = ft.AlertDialog(
                modal=True,
                title=ft.Text("Sicherung wiederherstellen?"),
                content=ft.Column(
                    [
                        ft.Text(f"Datei: {source.name}"),
                        ft.Text(
                            f"Erstellt: {_format_backup_time(manifest.get('created_at', '–'))}"
                        ),
                        ft.Text(
                            f"Bücher: {manifest.get('books', 0)} · "
                            f"EPUBs: {manifest.get('epubs', 0)} · "
                            f"Cover: {manifest.get('covers', 0)}"
                        ),
                        ft.Text(
                            "Datenbank, Cover und Archiv werden ersetzt. Die Konfiguration "
                            "bleibt unverändert. Die App bleibt geöffnet und lädt die "
                            "Bibliothek neu.",
                            size=12,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                    ],
                    spacing=8,
                    tight=True,
                ),
                actions=[
                    ft.TextButton("Abbrechen", on_click=cancel),
                    ft.FilledButton(
                        "Wiederherstellen",
                        icon=ft.Icons.RESTORE,
                        on_click=confirm,
                        style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR),
                    ),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
                data={"esc": cancel},
            )
            page.show_dialog(dialog)
            keep_busy = True
        finally:
            if not keep_busy:
                ctx.end_operation()

    async def do_restore(source: Path) -> None:
        ctx.snack("Sicherung wird wiederhergestellt …")
        ctx.lib.close()
        try:
            try:
                result = await asyncio.to_thread(restore_backup, cfg, source)
            except Exception as exc:
                log.exception("Wiederherstellung fehlgeschlagen")
                reload_library()
                ctx.snack(f"Wiederherstellung fehlgeschlagen: {exc}")
                return
            reload_library()
            ctx.snack(
                f"Wiederhergestellt: {result['books']} Bücher, "
                f"{result['epubs']} EPUBs, {result['covers']} Cover"
            )
        finally:
            ctx.end_operation()

    backup_btn = ft.PopupMenuButton(
        icon=ft.Icons.ARCHIVE,
        tooltip="Sicherung",
        items=[
            ft.PopupMenuItem(
                content=ft.Text("Sicherung erstellen …"),
                icon=ft.Icons.SAVE_ALT,
                on_click=backup_clicked,
            ),
            ft.PopupMenuItem(
                content=ft.Text("Sicherung wiederherstellen …"),
                icon=ft.Icons.RESTORE,
                on_click=restore_clicked,
            ),
        ],
    )

    def toggle_theme(e) -> None:
        dark = page.theme_mode == ft.ThemeMode.DARK
        page.theme_mode = ft.ThemeMode.LIGHT if dark else ft.ThemeMode.DARK
        theme_btn.icon = ft.Icons.DARK_MODE if dark else ft.Icons.LIGHT_MODE
        page.update()

    theme_btn = ft.IconButton(ft.Icons.LIGHT_MODE, tooltip="Light/Dark", on_click=toggle_theme)

    def show_about(e=None) -> None:
        view.reset_modifiers()
        page.show_dialog(build_about_dialog(cfg, page))

    def show_maintenance(e=None) -> None:
        view.reset_modifiers()
        open_maintenance_dialog(ctx, on_changed=on_changed)

    maintenance_btn = ft.IconButton(
        ft.Icons.CLEANING_SERVICES,
        tooltip="Wartung …",
        on_click=show_maintenance,
    )

    def show_shortcuts(e=None) -> None:
        if not is_dialog_open(page):
            view.reset_modifiers()
            page.show_dialog(build_shortcuts_dialog(page))

    shortcuts_btn = ft.IconButton(
        ft.Icons.KEYBOARD,
        tooltip="Tastenkürzel (F1)",
        on_click=show_shortcuts,
    )
    info_btn = ft.IconButton(
        ft.Icons.INFO_OUTLINE,
        tooltip="Über epuby",
        on_click=show_about,
    )
    library_appbar = ft.AppBar(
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
            view.import_btn,
            maintenance_btn,
            backup_btn,
            theme_btn,
            shortcuts_btn,
            info_btn,
            ft.Container(width=8),
        ],
        bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.ON_SURFACE),
    )
    page.appbar = library_appbar
    page.on_keyboard_event = build_library_keyboard_handler(page, show_shortcuts, view.on_keyboard)

    page.add(*library_controls)
    view.refresh()
    view.focus_modifiers()

    if migration["db_moved"] or migration["epubs_moved"]:
        ctx.snack(f"Bestehende Daten nach {cfg.db_dir.parent} migriert")

    set_app_icon(page, cfg.db_dir)
    show_splash(page, cfg.db_dir)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="epuby",
        description="EPUB-Bibliothek verwalten; ohne Optionen startet die Desktop-App.",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "-backup",
        "--backup",
        metavar="DATEI",
        type=Path,
        help="ZIP-Sicherung erstellen (ohne GUI), z. B. -backup ~/epuby/backup.zip",
    )
    group.add_argument(
        "-restore",
        "--restore",
        metavar="DATEI",
        type=Path,
        help="ZIP-Sicherung wiederherstellen (App vorher schließen)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="vorhandene Zieldatei bei -backup überschreiben",
    )
    return parser.parse_args(argv)


def _print_backup(result: dict) -> None:
    print(
        f"Sicherung erstellt: {result['path']} "
        f"({result['books']} Bücher, {result['epubs']} EPUBs, "
        f"{result['covers']} Cover, {_format_size(result['size'])})"
    )


def run(argv: list[str] | None = None) -> None:
    """Startet die Desktop-App oder führt ``-backup``/``-restore`` aus."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    # Frozen app: gebündelte Libraries nicht an den Flet-Client vererben,
    # sonst nutzt er die alte libstdc++ statt der System-Version (EGL-Fehler).
    restore_system_library_path(os.environ, getattr(sys, "_MEIPASS", None))
    args = _parse_args(argv)
    cfg = load_config()

    if args.backup:
        target = args.backup.expanduser()
        if target.suffix.lower() != ".zip":
            target = target.with_name(target.name + ".zip")
        if target.is_dir():
            raise SystemExit(f"Fehler: {target} ist ein Ordner")
        if target.exists() and not args.force:
            raise SystemExit(f"Fehler: {target} existiert bereits (--force zum Überschreiben)")
        try:
            result = create_backup(cfg, target)
        except (BackupError, OSError) as exc:
            raise SystemExit(f"Fehler: {exc}") from exc
        _print_backup(result)
        return

    if args.restore:
        try:
            result = restore_backup(cfg, args.restore)
        except (BackupError, OSError) as exc:
            raise SystemExit(f"Fehler: {exc}") from exc
        print(
            f"Wiederhergestellt: {result['books']} Bücher, "
            f"{result['epubs']} EPUBs, {result['covers']} Cover"
        )
        if result["config_in_backup"]:
            print("Hinweis: Die Konfiguration aus der Sicherung wurde nicht übernommen.")
        return

    cfg.db_dir.mkdir(parents=True, exist_ok=True)
    ft.run(main, assets_dir=str(cfg.db_dir))
