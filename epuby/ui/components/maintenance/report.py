"""Darstellung des Wartungsberichts nach einem Lauf."""

from __future__ import annotations

import flet as ft

from epuby.core.maintenance import MaintenanceResult
from epuby.ui.components.maintenance.text import result_lines


def build_result_controls(result: MaintenanceResult) -> list[ft.Control]:
    """Zusammenfassung und aufgeschlüsselte Fehler als Control-Liste."""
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
    return controls


def build_result_content(result: MaintenanceResult) -> ft.Column:
    """Scrollbare Berichtsspalte in passender Höhe."""
    controls = build_result_controls(result)
    return ft.Column(
        controls,
        spacing=8,
        tight=True,
        scroll=ft.ScrollMode.AUTO,
        height=min(420, 100 + 30 * len(controls)),
        width=640,
    )
