"""Sicherung erstellen und wiederherstellen in der App."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import flet as ft

from epuby.core.backup import create_backup, inspect_backup, restore_backup
from epuby.core.config import Config
from epuby.ui.app.formatting import format_backup_time, format_size
from epuby.ui.context import AppContext

log = logging.getLogger(__name__)


def build_restore_confirm_dialog(
    page: ft.Page,
    source: Path,
    manifest: dict,
    on_confirm: Callable[[], None],
    on_cancel: Callable[[], None],
) -> ft.AlertDialog:
    """Rückfragedialog vor dem Ersetzen von DB, Covern und Archiv."""

    def confirm(e2) -> None:
        page.pop_dialog()
        on_confirm()

    def cancel(e2) -> None:
        on_cancel()
        page.pop_dialog()

    return ft.AlertDialog(
        modal=True,
        title=ft.Text("Sicherung wiederherstellen?"),
        content=ft.Column(
            [
                ft.Text(f"Datei: {source.name}"),
                ft.Text(f"Erstellt: {format_backup_time(manifest.get('created_at', '–'))}"),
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


class BackupActions:
    """Steuert Sicherung, Rückfrage, Wiederherstellung und Bibliotheks-Reload."""

    def __init__(
        self,
        page: ft.Page,
        ctx: AppContext,
        cfg: Config,
        view: object,
        reload_library: Callable[[], None],
    ) -> None:
        self.page = page
        self.ctx = ctx
        self.cfg = cfg
        self.view = view
        self.reload_library = reload_library

    def build_menu(self) -> ft.PopupMenuButton:
        return ft.PopupMenuButton(
            icon=ft.Icons.ARCHIVE,
            tooltip="Sicherung",
            items=[
                ft.PopupMenuItem(
                    content=ft.Text("Sicherung erstellen …"),
                    icon=ft.Icons.SAVE_ALT,
                    on_click=self.backup_clicked,
                ),
                ft.PopupMenuItem(
                    content=ft.Text("Sicherung wiederherstellen …"),
                    icon=ft.Icons.RESTORE,
                    on_click=self.restore_clicked,
                ),
            ],
        )

    async def backup_clicked(self, e) -> None:
        ctx, cfg = self.ctx, self.cfg
        self.view.reset_modifiers()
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
            size = format_size(result["size"])
            ctx.snack(
                f"Sicherung erstellt: {result['path'].name} ({result['books']} Bücher, {size})"
            )
        finally:
            ctx.end_operation()

    async def restore_clicked(self, e) -> None:
        ctx, cfg = self.ctx, self.cfg
        self.view.reset_modifiers()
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
            dialog = build_restore_confirm_dialog(
                self.page,
                source,
                manifest,
                on_confirm=lambda: self.page.run_task(self._do_restore, source),
                on_cancel=ctx.end_operation,
            )
            self.page.show_dialog(dialog)
            keep_busy = True
        finally:
            if not keep_busy:
                ctx.end_operation()

    async def _do_restore(self, source: Path) -> None:
        ctx, cfg = self.ctx, self.cfg
        ctx.snack("Sicherung wird wiederhergestellt …")
        ctx.lib.close()
        try:
            try:
                result = await asyncio.to_thread(restore_backup, cfg, source)
            except Exception as exc:
                log.exception("Wiederherstellung fehlgeschlagen")
                self.reload_library()
                ctx.snack(f"Wiederherstellung fehlgeschlagen: {exc}")
                return
            self.reload_library()
            ctx.snack(
                f"Wiederhergestellt: {result['books']} Bücher, "
                f"{result['epubs']} EPUBs, {result['covers']} Cover"
            )
        finally:
            ctx.end_operation()
