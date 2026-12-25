"""Zusätzliche Bestätigungsdialoge für destruktive Wartungsaktionen."""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from epuby.core.maintenance import MaintenanceOptions, MaintenanceScan
from epuby.ui.components.maintenance.text import format_size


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
