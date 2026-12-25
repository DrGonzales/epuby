"""Tastatur-Handler der Bibliotheksansicht samt Dialogschutz."""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from epuby.ui.shortcuts import handle_dialog_escape, is_dialog_open, matches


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
