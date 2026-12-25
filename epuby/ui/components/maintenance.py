"""Wartungsdialog: Vorschau, sichere Auswahl und Ergebnisbericht (Todo 25)."""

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
from epuby.ui.context import AppContext

log = logging.getLogger(__name__)

CATEGORY_KEYS = (
    "orphan_covers",
    "stale_caches",
    "missing_covers",
    "sync",
    "empty_trash",
    "trash_invalid",
)


def format_size(size: int) -> str:
    """Größe in KB/MB wie in der App üblich."""
    if size >= 1_000_000:
        return f"{size / 1_000_000:.1f} MB"
    return f"{max(1, round(size / 1000))} KB"


def available_categories(scan: MaintenanceScan) -> set[str]:
    available: set[str] = set()
    if scan.orphan_covers:
        available.add("orphan_covers")
    if scan.stale_reader_caches:
        available.add("stale_caches")
    if scan.missing_covers:
        available.add("missing_covers")
    if scan.missing_archive or scan.unindexed_epubs:
        available.add("sync")
    if scan.trash_files:
        available.add("empty_trash")
    if scan.invalid_epubs:
        available.add("trash_invalid")
    return available


def default_selection(scan: MaintenanceScan) -> dict[str, bool]:
    """Standard: Reste entfernen und Cover reparieren; Destruktives bleibt aus."""
    available = available_categories(scan)
    return {
        "orphan_covers": "orphan_covers" in available,
        "stale_caches": "stale_caches" in available,
        "missing_covers": "missing_covers" in available,
        "sync": "sync" in available,
        "empty_trash": False,
        "trash_invalid": False,
    }


def options_from_selection(
    selection: dict[str, bool], available: set[str] | None = None
) -> MaintenanceOptions:
    def chosen(key: str) -> bool:
        if available is not None and key not in available:
            return False
        return bool(selection.get(key))

    return MaintenanceOptions(
        clean_covers=chosen("orphan_covers"),
        clean_reader_caches=chosen("stale_caches"),
        repair_covers=chosen("missing_covers"),
        sync=chosen("sync"),
        empty_trash=chosen("empty_trash"),
        trash_invalid=chosen("trash_invalid"),
    )


def needs_extra_confirmation(options: MaintenanceOptions) -> bool:
    return bool(options.empty_trash or options.trash_invalid)


def _limited(items: list[str], limit: int = 5) -> list[str]:
    if len(items) <= limit:
        return items
    return [*items[:limit], f"… und {len(items) - limit} weitere"]


def _scan_details(scan: MaintenanceScan) -> list[tuple[str, str]]:
    """Detailzeilen unter den Hauptkategorien (Drift, defekte EPUBs)."""
    details: list[tuple[str, str]] = []
    if scan.missing_archive:
        lines = _limited(
            [
                f"Fehlende Archivdatei: {item.file_path or '–'} ({item.title})"
                for item in scan.missing_archive
            ]
        )
        details.extend(("missing_archive", line) for line in lines)
    if scan.unindexed_epubs:
        lines = _limited([f"Unindiziertes EPUB: {item.rel}" for item in scan.unindexed_epubs])
        details.extend(("unindexed", line) for line in lines)
    if scan.invalid_epubs:
        lines = _limited(
            [f"Defektes EPUB: {item.rel} – {item.reason}" for item in scan.invalid_epubs]
        )
        details.extend(("invalid", line) for line in lines)
    return details


def build_extra_confirmation_dialog(
    page: object,
    scan: MaintenanceScan,
    options: MaintenanceOptions,
    on_confirm: Callable[[], None],
) -> ft.AlertDialog:
    """Zusätzliche Bestätigung für Papierkorb-Leerung und defekte EPUBs."""

    def cancel(e=None) -> None:
        page.pop_dialog()

    def confirm(e=None) -> None:
        page.pop_dialog()
        on_confirm()

    lines: list[ft.Control] = []
    if options.empty_trash:
        bytes_total = sum(item.size for item in scan.trash_files)
        lines.append(
            ft.Text(
                f"Papierkorb endgültig leeren: {len(scan.trash_files)} Dateien "
                f"({format_size(bytes_total)}) werden dauerhaft gelöscht. "
                "Der Ordner .trash/ bleibt bestehen.",
                size=13,
            )
        )
    if options.trash_invalid:
        lines.append(
            ft.Text(
                f"Defekte EPUBs: {len(scan.invalid_epubs)} nicht indexierbare Dateien "
                "werden kollisionssicher in den Papierkorb .trash/ verschoben und "
                "aus der Bibliothek entfernt.",
                size=13,
            )
        )
    lines.append(
        ft.Text(
            "Diese Aktionen sind nicht automatisch umkehrbar.",
            size=12,
            color=ft.Colors.ERROR,
        )
    )
    return ft.AlertDialog(
        modal=True,
        title=ft.Text("Wartung bestätigen"),
        content=ft.Column(lines, spacing=8, tight=True),
        actions=[
            ft.TextButton("Abbrechen", on_click=cancel),
            ft.FilledButton(
                "Fortfahren",
                on_click=confirm,
                style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR),
            ),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
        data={"esc": cancel},
    )


def result_lines(result: MaintenanceResult) -> list[str]:
    """Zusammenfassung des Wartungsberichts (Anzahl und Bytes je Kategorie)."""
    lines: list[str] = []
    if result.orphan_covers_removed:
        lines.append(
            f"Verwaiste Cover entfernt: {result.orphan_covers_removed} "
            f"({format_size(result.orphan_cover_bytes)})"
        )
    if result.stale_caches_removed:
        lines.append(
            f"Veraltete Reader-Caches entfernt: {result.stale_caches_removed} "
            f"({format_size(result.stale_cache_bytes)})"
        )
    if result.covers_repaired:
        lines.append(f"Fehlende Cover neu erzeugt: {result.covers_repaired}")
    if result.sync:
        stats = result.sync
        sync_changed = any(
            stats.get(key, 0)
            for key in ("added", "updated", "removed", "failed", "covers_repaired")
        )
        if sync_changed:
            parts = [
                f"{stats.get('added', 0)} neu",
                f"{stats.get('updated', 0)} aktualisiert",
                f"{stats.get('removed', 0)} entfernt",
                f"{stats.get('unchanged', 0)} unverändert",
            ]
            if stats.get("failed", 0):
                parts.append(f"{stats['failed']} fehlgeschlagen")
            lines.append("Abgleich: " + ", ".join(parts))
    if result.invalid_epubs_moved:
        lines.append(
            f"Defekte EPUBs in den Papierkorb verschoben: "
            f"{result.invalid_epubs_moved} ({format_size(result.invalid_epub_bytes)})"
        )
    if result.trash_files_removed:
        lines.append(
            f"Papierkorb geleert: {result.trash_files_removed} Dateien "
            f"({format_size(result.trash_bytes_freed)})"
        )
    if result.freed_bytes:
        lines.append(f"Insgesamt freigegeben: {format_size(result.freed_bytes)}")
    if not lines and not result.errors:
        lines.append("Keine Änderungen vorgenommen.")
    return lines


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
        loading = ft.Column(
            [
                ft.Row(
                    [
                        ft.ProgressRing(width=18, height=18),
                        ft.Text("Bestand wird geprüft …"),
                    ],
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                )
            ],
            spacing=8,
            tight=True,
        )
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
            return

        self.available = available_categories(scan)
        self.selection = default_selection(scan)
        details = _scan_details(scan)
        controls: list[ft.Control] = []
        checkboxes: dict[str, ft.Checkbox] = {}
        run_btn: ft.FilledButton | None = None

        def on_toggle(e=None, key: str | None = None) -> None:
            if key is None:
                return
            cb = checkboxes[key]
            self.selection[key] = bool(cb.value)
            if run_btn is not None:
                run_btn.disabled = not any(
                    self.selection.get(k) and k in self.available for k in CATEGORY_KEYS
                )
                self._update(run_btn)

        def add_row(
            key: str,
            title: str,
            detail: str,
            *,
            warning: bool = False,
        ) -> None:
            available = key in self.available
            cb = ft.Checkbox(
                label=title,
                value=bool(self.selection.get(key)) if available else False,
                disabled=not available,
                on_change=lambda e, k=key: on_toggle(e, k),
            )
            checkboxes[key] = cb
            controls.append(cb)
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
        sync_parts: list[str] = []
        if scan.missing_archive:
            sync_parts.append(f"{len(scan.missing_archive)} fehlende Archivdateien")
        if scan.unindexed_epubs:
            sync_parts.append(f"{len(scan.unindexed_epubs)} unindizierte EPUBs")
        add_row(
            "sync",
            "Abgleich zwischen Datenbank und Archiv",
            " · ".join(sync_parts) if sync_parts else "Keine Abweichungen",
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
        for _, line in details:
            controls.append(
                ft.Text(
                    line,
                    size=11,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                    selectable=True,
                )
            )

        initial_any = any(self.selection.get(k) and k in self.available for k in CATEGORY_KEYS)
        run_btn = ft.FilledButton(
            "Ausführen",
            icon=ft.Icons.CLEANING_SERVICES,
            disabled=not initial_any,
            on_click=self.on_run_clicked,
        )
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
        dialog.content = ft.Column(
            [
                ft.Row(
                    [
                        ft.ProgressRing(width=18, height=18),
                        ft.Text("Wartung läuft …"),
                    ],
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                )
            ],
            spacing=8,
            tight=True,
        )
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
