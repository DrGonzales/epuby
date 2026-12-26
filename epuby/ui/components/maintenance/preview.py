"""Aufbau der Wartungsvorschau: Ladezustand, Kategorien, Checkboxen und Details."""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from epuby.core.maintenance import MaintenanceScan
from epuby.ui.components.maintenance.text import format_size, scan_details


def loading_content(label: str) -> ft.Column:
    """Ladeanzeige mit Fortschrittsring und Beschriftung."""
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


def clean_content() -> ft.Column:
    """Hinweis, wenn die Bibliothek keine Auffälligkeiten zeigt."""
    return ft.Column(
        [
            ft.Text(
                "Die Bibliothek ist in Ordnung – keine Dateileichen, "
                "fehlenden Cover oder Abweichungen gefunden."
            )
        ],
        spacing=8,
        tight=True,
    )


def sync_detail(scan: MaintenanceScan) -> str:
    """Kurztext für die Sync-Kategorie in der Vorschau."""
    parts: list[str] = []
    if scan.missing_archive:
        parts.append(f"{len(scan.missing_archive)} fehlende Archivdateien")
    if scan.unindexed_epubs:
        parts.append(f"{len(scan.unindexed_epubs)} unindizierte EPUBs")
    return " · ".join(parts) if parts else "Keine Abweichungen"


def build_preview_controls(
    scan: MaintenanceScan,
    selection: dict[str, bool],
    available: set[str],
    *,
    on_toggle: Callable,
    on_run: Callable,
) -> tuple[list[ft.Control], dict[str, ft.Checkbox], ft.FilledButton]:
    """Erzeugt Kategorie-Checkboxen, Detailzeilen und den Ausführen-Button."""
    controls: list[ft.Control] = []
    checkboxes: dict[str, ft.Checkbox] = {}
    run_btn = ft.FilledButton(
        "Ausführen",
        icon=ft.Icons.CLEANING_SERVICES,
        on_click=on_run,
    )

    def add_row(
        key: str,
        title: str,
        detail: str,
        *,
        warning: bool = False,
    ) -> None:
        is_available = key in available
        checkbox = ft.Checkbox(
            label=title,
            value=bool(selection.get(key)) if is_available else False,
            disabled=not is_available,
            on_change=lambda e, k=key: on_toggle(e, k, checkboxes, run_btn),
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
        sync_detail(scan),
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
