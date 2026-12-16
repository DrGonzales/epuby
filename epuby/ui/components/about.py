"""Über-Dialog: App-Version, Laufzeit und Datenpfade (Todo 22).

Die Werte werden in :func:`about_entries` framework-nah, aber ohne Page
zusammengestellt; :func:`build_about_dialog` verpackt sie in einen Flet-Dialog.
"""

from __future__ import annotations

import platform
import webbrowser

import flet as ft

from epuby.core.config import Config
from epuby.core.version import app_version

REPO_URL = "https://github.com/DrGonzales/epuby"
LICENSE_NAME = "Apache 2.0"


def version_label() -> str:
    """Version mit vorangestelltem ``v`` (für Badge und Anzeige)."""
    return f"v{app_version()}"


def flet_version() -> str:
    """Installierte Flet-Version; ``unbekannt`` als Fallback."""
    return getattr(ft, "__version__", "") or "unbekannt"


def about_entries(cfg: Config) -> list[tuple[str, str]]:
    """Label/Wert-Paare für den Dialog (ohne GUI testbar)."""
    return [
        ("App-Version", app_version()),
        ("Flet", flet_version()),
        ("Python", platform.python_version()),
        ("Datenbank", str(cfg.db_dir)),
        ("Archiv", str(cfg.archive_dir)),
        ("Lizenz", LICENSE_NAME),
    ]


def open_repository() -> str:
    """Öffnet das Repository im Standardbrowser und liefert die URL (testbar)."""
    webbrowser.open(REPO_URL)
    return REPO_URL


def build_about_dialog(cfg: Config, page: ft.Page) -> ft.AlertDialog:
    """Baut den „Über epuby“-Dialog; der Aufrufer zeigt ihn via ``show_dialog``."""

    def close(e=None) -> None:
        page.pop_dialog()

    entries = [
        ft.Column(
            [
                ft.Text(label, size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Text(value, size=13, selectable=True),
            ],
            spacing=0,
            tight=True,
        )
        for label, value in about_entries(cfg)
    ]
    content = ft.Column(
        [
            ft.Text(
                "Lokale EPUB-Bibliothek – Metadaten, Reader und Archiv.",
                size=12,
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            *entries,
            ft.Row(
                [
                    ft.Text("Repository", size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.TextButton(
                        REPO_URL,
                        icon=ft.Icons.OPEN_IN_NEW,
                        on_click=lambda e: open_repository(),
                    ),
                ],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            ft.Text(
                "Danke an alle, die epuby nutzen und verbessern!",
                size=12,
                italic=True,
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
        ],
        spacing=12,
        tight=True,
        width=460,
    )
    return ft.AlertDialog(
        modal=True,
        title=ft.Text("Über epuby"),
        content=content,
        actions=[ft.TextButton("Schließen", on_click=close)],
        actions_alignment=ft.MainAxisAlignment.END,
    )
