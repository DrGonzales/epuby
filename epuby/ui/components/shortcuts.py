"""Hilfe-Dialog „Tastenkürzel“ mit allen Keymap-Abschnitten (Todo 28)."""

from __future__ import annotations

import flet as ft

from epuby.ui.shortcuts import (
    DETAIL_SHORTCUTS,
    DIALOG_SHORTCUTS,
    LIBRARY_SHORTCUTS,
    READER_SHORTCUTS,
    Shortcut,
)

SECTIONS: tuple[tuple[str, tuple[Shortcut, ...]], ...] = (
    ("Bibliothek", LIBRARY_SHORTCUTS),
    ("Detail-Dialog", DETAIL_SHORTCUTS),
    ("Reader", READER_SHORTCUTS),
    ("Dialoge", DIALOG_SHORTCUTS),
)


def _section(title: str, entries: tuple[Shortcut, ...]) -> ft.Control:
    rows: list[ft.Control] = []
    for entry in entries:
        rows.append(
            ft.Row(
                [
                    ft.Container(
                        content=ft.Text(entry.combo, size=12, weight=ft.FontWeight.W_600),
                        width=170,
                    ),
                    ft.Text(entry.description, size=12, expand=True),
                ],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.START,
            )
        )
    return ft.Column(
        [
            ft.Text(title, size=13, weight=ft.FontWeight.BOLD),
            *rows,
        ],
        spacing=4,
        tight=True,
    )


def build_shortcuts_dialog(page: ft.Page) -> ft.AlertDialog:
    """Baut den Dialog „Tastenkürzel“; angezeigt wird er via ``show_dialog``."""
    win_h = getattr(getattr(page, "window", None), "height", None) or 860
    body_h = max(240, min(540, int(win_h) - 240))

    def close(e=None) -> None:
        page.pop_dialog()

    content = ft.Column(
        [_section(title, entries) for title, entries in SECTIONS],
        spacing=16,
        tight=True,
        scroll=ft.ScrollMode.AUTO,
        height=body_h,
        width=560,
    )
    return ft.AlertDialog(
        modal=True,
        title=ft.Text("Tastenkürzel"),
        content=content,
        actions=[ft.TextButton("Schließen", on_click=close)],
        actions_alignment=ft.MainAxisAlignment.END,
    )
