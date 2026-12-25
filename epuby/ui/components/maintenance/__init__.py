"""Wartungsdialog: Vorschau, sichere Auswahl und Ergebnisbericht (Todo 25)."""

from __future__ import annotations

from epuby.ui.components.maintenance.categories import (
    CATEGORY_KEYS,
    available_categories,
    default_selection,
    needs_extra_confirmation,
    options_from_selection,
)
from epuby.ui.components.maintenance.dialogs import build_extra_confirmation_dialog
from epuby.ui.components.maintenance.flow import MaintenanceFlow, open_maintenance_dialog
from epuby.ui.components.maintenance.text import format_size, result_lines

__all__ = [
    "CATEGORY_KEYS",
    "MaintenanceFlow",
    "available_categories",
    "build_extra_confirmation_dialog",
    "default_selection",
    "format_size",
    "needs_extra_confirmation",
    "open_maintenance_dialog",
    "options_from_selection",
    "result_lines",
]
