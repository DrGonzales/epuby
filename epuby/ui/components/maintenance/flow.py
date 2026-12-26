"""Ablaufsteuerung des Wartungsdialogs: Vorschau, Lauf und Bericht."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable

import flet as ft

from epuby.core.maintenance import (
    MaintenanceOptions,
    MaintenanceResult,
    MaintenanceScan,
    run_maintenance,
    scan_maintenance,
)
from epuby.ui.components.maintenance.categories import (
    CATEGORY_KEYS,
    available_categories,
    default_selection,
    needs_extra_confirmation,
    options_from_selection,
)
from epuby.ui.components.maintenance.dialogs import build_extra_confirmation_dialog
from epuby.ui.components.maintenance.preview import (
    build_preview_controls,
    clean_content,
    loading_content,
)
from epuby.ui.components.maintenance.report import build_result_content
from epuby.ui.context import AppContext

log = logging.getLogger(__name__)


class MaintenanceFlow:
    """Steuert Ladezustand, Vorschau, Bestätigung, Worker-Lauf und Bericht."""

    def __init__(
        self,
        ctx: AppContext,
        on_changed: Callable[[], None] | None = None,
        *,
        scan_fn: Callable = scan_maintenance,
        run_fn: Callable = run_maintenance,
    ) -> None:
        self.ctx = ctx
        self.page = ctx.page
        self.on_changed = on_changed
        self.scan_fn = scan_fn
        self.run_fn = run_fn
        self.scan: MaintenanceScan | None = None
        self.options = MaintenanceOptions()
        self.selection: dict[str, bool] = {}
        self.available: set[str] = set()
        self.running = False
        self.dialog: ft.AlertDialog | None = None

    def _update(self, control: object | None = None) -> None:
        target = control if control is not None else self.dialog
        try:
            if getattr(target, "page", None) is not None:
                target.update()
            else:
                update = getattr(self.page, "update", None)
                if update is not None:
                    update()
        except Exception:
            log.debug("UI-Update während Wartung fehlgeschlagen", exc_info=True)

    def open(self) -> ft.AlertDialog | None:
        if self.ctx.busy:
            self.ctx.snack("Es läuft bereits eine Datenoperation – bitte warten.")
            return None
        loading = loading_content("Bestand wird geprüft …")
        self.dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Wartung …"),
            content=loading,
            actions=[],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        self.page.show_dialog(self.dialog)
        self.page.run_task(self.load_scan)
        return self.dialog

    async def load_scan(self) -> None:
        dialog = self.dialog
        if dialog is None:
            return
        try:
            books = self.ctx.lib.repo.all_books()
            scan = await asyncio.to_thread(
                self.scan_fn,
                self.ctx.lib.archive_dir,
                self.ctx.lib.data_dir,
                books,
            )
        except Exception as exc:
            log.exception("Wartungsscan fehlgeschlagen")
            dialog.content = ft.Text(f"Bestand konnte nicht geprüft werden: {exc}")
            dialog.actions = [ft.TextButton("Schließen", on_click=lambda e: self.page.pop_dialog())]
            self._update()
            return
        self.show_preview(scan)

    def show_preview(self, scan: MaintenanceScan) -> None:
        dialog = self.dialog
        if dialog is None:
            return
        self.scan = scan
        dialog.title = ft.Text("Wartung …")
        dialog.actions_alignment = ft.MainAxisAlignment.END
        if scan.is_clean:
            self._show_clean(dialog)
            return
        self.available = available_categories(scan)
        self.selection = default_selection(scan)
        controls, checkboxes, run_btn = self._build_preview_controls(scan)
        initial_any = any(
            self.selection.get(key) and key in self.available for key in CATEGORY_KEYS
        )
        run_btn.disabled = not initial_any
        dialog.content = ft.Column(
            controls,
            spacing=4,
            tight=True,
            scroll=ft.ScrollMode.AUTO,
            height=min(460, 120 + 62 * len(controls)),
            width=640,
        )
        dialog.actions = [
            ft.TextButton("Abbrechen", on_click=lambda e: self.page.pop_dialog()),
            run_btn,
        ]
        self._update()

    def _show_clean(self, dialog: ft.AlertDialog) -> None:
        dialog.content = clean_content()
        dialog.actions = [ft.TextButton("Schließen", on_click=lambda e: self.page.pop_dialog())]
        self._update()

    def _build_preview_controls(
        self, scan: MaintenanceScan
    ) -> tuple[list[ft.Control], dict[str, ft.Checkbox], ft.FilledButton]:
        return build_preview_controls(
            scan,
            self.selection,
            self.available,
            on_toggle=self._on_toggle,
            on_run=self.on_run_clicked,
        )

    def _on_toggle(
        self,
        e,
        key: str,
        checkboxes: dict[str, ft.Checkbox],
        run_btn: ft.FilledButton,
    ) -> None:
        checkbox = checkboxes[key]
        self.selection[key] = bool(checkbox.value)
        run_btn.disabled = not any(
            self.selection.get(candidate) and candidate in self.available
            for candidate in CATEGORY_KEYS
        )
        self._update(run_btn)

    def on_run_clicked(self, e=None) -> None:
        if self.running or self.scan is None:
            return
        options = options_from_selection(self.selection, self.available)
        if not any(
            (
                options.clean_covers,
                options.clean_reader_caches,
                options.repair_covers,
                options.sync,
                options.empty_trash,
                options.trash_invalid,
            )
        ):
            return
        self.options = options
        if needs_extra_confirmation(options):
            assert self.dialog is not None
            confirm = build_extra_confirmation_dialog(
                self.page,
                self.scan,
                options,
                on_confirm=self.start_run,
            )
            self.page.show_dialog(confirm)
        else:
            self.start_run()

    def start_run(self) -> None:
        if self.running or self.dialog is None:
            return
        if not self.ctx.begin_operation("Wartung"):
            self.ctx.snack("Es läuft bereits eine Datenoperation – bitte warten.")
            return
        self.running = True
        self.page.run_task(self.execute)

    async def execute(self) -> None:
        dialog = self.dialog
        if dialog is None:
            self.ctx.end_operation()
            self.running = False
            return
        dialog.data = {"esc": False}
        dialog.content = loading_content("Wartung läuft …")
        dialog.actions = []
        self._update()
        result: MaintenanceResult
        try:
            result = await asyncio.to_thread(
                self.run_fn,
                self.ctx.lib.archive_dir,
                self.ctx.lib.data_dir,
                self.options,
            )
        except Exception as exc:
            log.exception("Wartung fehlgeschlagen")
            result = MaintenanceResult(errors=[f"Wartung fehlgeschlagen: {exc}"])
        finally:
            self.ctx.end_operation()
            self.running = False
        self.show_result(result)

    def show_result(self, result: MaintenanceResult) -> None:
        dialog = self.dialog
        if dialog is None:
            return
        dialog.data = {}
        dialog.content = build_result_content(result)
        dialog.actions = [ft.FilledButton("Schließen", on_click=lambda e: self.page.pop_dialog())]
        if result.library_changed and self.on_changed is not None:
            try:
                self.on_changed()
            except Exception:
                log.exception("Bibliotheksansicht nach Wartung konnte nicht aktualisiert werden")
        self._update()


def open_maintenance_dialog(
    ctx: AppContext,
    on_changed: Callable[[], None] | None = None,
    *,
    scan_fn: Callable = scan_maintenance,
    run_fn: Callable = run_maintenance,
) -> ft.AlertDialog | None:
    """Öffnet „Wartung …“ mit read-only Vorschau und anschließendem Bericht."""
    flow = MaintenanceFlow(ctx, on_changed, scan_fn=scan_fn, run_fn=run_fn)
    dialog = flow.open()
    if dialog is not None:
        dialog.data = {"flow": flow}
    return dialog
