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
from epuby.ui.components.maintenance.text import format_size, result_lines, scan_details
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
        loading = _loading_content("Bestand wird geprüft …")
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
        dialog.content = ft.Column(
            [
                ft.Text(
                    "Die Bibliothek ist in Ordnung – keine Dateileichen, "
                    "fehlenden Cover oder Abweichungen gefunden."
                )
            ],
            spacing=8,
            tight=True,
        )
        dialog.actions = [ft.TextButton("Schließen", on_click=lambda e: self.page.pop_dialog())]
        self._update()

    def _build_preview_controls(
        self, scan: MaintenanceScan
    ) -> tuple[list[ft.Control], dict[str, ft.Checkbox], ft.FilledButton]:
        controls: list[ft.Control] = []
        checkboxes: dict[str, ft.Checkbox] = {}
        run_btn = ft.FilledButton(
            "Ausführen",
            icon=ft.Icons.CLEANING_SERVICES,
            on_click=self.on_run_clicked,
        )

        def add_row(
            key: str,
            title: str,
            detail: str,
            *,
            warning: bool = False,
        ) -> None:
            available = key in self.available
            checkbox = ft.Checkbox(
                label=title,
                value=bool(self.selection.get(key)) if available else False,
                disabled=not available,
                on_change=lambda e, k=key: self._on_toggle(e, k, checkboxes, run_btn),
            )
            checkboxes[key] = checkbox
            controls.append(checkbox)
            controls.append(
                ft.Container(
                    content=ft.Text(
                        detail,
                        size=11,
                        color=ft.Colors.ERROR if warning else ft.Colors.ON_SURFACE_VARIANT,
                    ),
                    padding=ft.Padding(left=32, right=0, top=0, bottom=4),
                )
            )

        add_row(
            "orphan_covers",
            "Verwaiste Cover entfernen",
            f"{len(scan.orphan_covers)} Dateien · "
            f"{format_size(sum(item.size for item in scan.orphan_covers))}",
        )
        add_row(
            "stale_caches",
            "Veraltete Reader-Caches entfernen",
            f"{len(scan.stale_reader_caches)} Cache-Ordner · "
            f"{format_size(sum(item.size for item in scan.stale_reader_caches))}",
        )
        add_row(
            "missing_covers",
            "Fehlende Cover neu erzeugen",
            f"{len(scan.missing_covers)} Bücher",
        )
        add_row(
            "sync",
            "Abgleich zwischen Datenbank und Archiv",
            _sync_detail(scan),
        )
        trash_epubs = sum(1 for item in scan.trash_files if item.path.suffix.lower() == ".epub")
        add_row(
            "empty_trash",
            "Papierkorb endgültig leeren",
            f"{len(scan.trash_files)} Dateien · "
            f"{format_size(sum(item.size for item in scan.trash_files))} · "
            f"davon {trash_epubs} EPUBs",
            warning=True,
        )
        add_row(
            "trash_invalid",
            "Defekte EPUBs in den Papierkorb verschieben",
            f"{len(scan.invalid_epubs)} EPUBs · "
            f"{format_size(sum(item.size for item in scan.invalid_epubs))}",
            warning=True,
        )
        for _, line in scan_details(scan):
            controls.append(
                ft.Text(
                    line,
                    size=11,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                    selectable=True,
                )
            )
        return controls, checkboxes, run_btn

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
        dialog.content = _loading_content("Wartung läuft …")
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
        controls: list[ft.Control] = [ft.Text(line, size=13) for line in result_lines(result)]
        if result.errors:
            controls.append(
                ft.Text(
                    f"Fehler ({len(result.errors)}):",
                    size=13,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.ERROR,
                )
            )
            for error in result.errors:
                controls.append(ft.Text(error, size=12, color=ft.Colors.ERROR, selectable=True))
        dialog.content = ft.Column(
            controls,
            spacing=8,
            tight=True,
            scroll=ft.ScrollMode.AUTO,
            height=min(420, 100 + 30 * len(controls)),
            width=640,
        )
        dialog.actions = [ft.FilledButton("Schließen", on_click=lambda e: self.page.pop_dialog())]
        if result.library_changed and self.on_changed is not None:
            try:
                self.on_changed()
            except Exception:
                log.exception("Bibliotheksansicht nach Wartung konnte nicht aktualisiert werden")
        self._update()


def _loading_content(label: str) -> ft.Column:
    return ft.Column(
        [
            ft.Row(
                [
                    ft.ProgressRing(width=18, height=18),
                    ft.Text(label),
                ],
                spacing=12,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )
        ],
        spacing=8,
        tight=True,
    )


def _sync_detail(scan: MaintenanceScan) -> str:
    parts: list[str] = []
    if scan.missing_archive:
        parts.append(f"{len(scan.missing_archive)} fehlende Archivdateien")
    if scan.unindexed_epubs:
        parts.append(f"{len(scan.unindexed_epubs)} unindizierte EPUBs")
    return " · ".join(parts) if parts else "Keine Abweichungen"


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
