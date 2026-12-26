"""Bausteine des Detail-Dialogs: Eingabefelder, Infos, Cover und Aktionen."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import flet as ft

from epuby.core.authors import format_authors
from epuby.core.library import Book
from epuby.ui.views.detail.formatting import export_truncated, format_exported, plain_description


@dataclass
class DetailFields:
    """Bearbeitbare Metadatenfelder samt Export-Vermerk."""

    title: ft.TextField
    authors: ft.TextField
    series: ft.TextField
    tags: ft.TextField
    exported: ft.Text


@dataclass(frozen=True)
class DetailActions:
    """Callbacks der Aktionsleiste im Detail-Dialog."""

    delete: Callable
    close: Callable
    export: Callable
    read: Callable
    save: Callable


def build_fields(b: Book) -> DetailFields:
    """Erzeugt die vorbelegten Metadatenfelder für ein Buch."""
    return DetailFields(
        title=ft.TextField(label="Titel", value=b.title, dense=True),
        authors=ft.TextField(
            label="Autor(en), mit Semikolon getrennt",
            value=format_authors(b.authors),
            dense=True,
        ),
        series=ft.TextField(label="Serie", value=b.series, dense=True),
        tags=ft.TextField(label="Tags, kommagetrennt", value=", ".join(b.tags), dense=True),
        exported=ft.Text(format_exported(b.last_exported), size=12, expand=True, selectable=True),
    )


def info_row(label: str, value: str) -> ft.Control:
    """Schreibgeschützte Textzeile für Datei- und Buchinformationen."""
    return info_row_control(label, ft.Text(value or "–", size=12, expand=True, selectable=True))


def info_row_control(label: str, value: ft.Control) -> ft.Control:
    """Zeile mit festem Label und beliebigem Wert-Control."""
    return ft.Row(
        [
            ft.Text(label, size=12, width=120, color=ft.Colors.ON_SURFACE_VARIANT),
            value,
        ],
        spacing=8,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )


def build_details(b: Book, collections: list[str], fields: DetailFields, body_h: int) -> ft.Column:
    """Metadatenfelder und schreibgeschützte Datei-Infos als Scrollspalte."""
    ids = "; ".join(f"{i['scheme']}: {i['value']}" for i in b.identifiers)
    desc = plain_description(b.description)
    return ft.Column(
        [
            ft.Text("Metadaten bearbeiten", size=13, weight=ft.FontWeight.BOLD),
            fields.title,
            fields.authors,
            fields.series,
            fields.tags,
            ft.Divider(height=16),
            ft.Text("Datei-Infos (schreibgeschützt)", size=13, weight=ft.FontWeight.BOLD),
            info_row("Verlag", "; ".join(b.publisher)),
            info_row("Datum", b.pubdate),
            info_row("Sprache", b.language),
            info_row("Sammlungen", ", ".join(collections)),
            info_row("Identifier", ids),
            info_row("Datei", b.path.name),
            info_row("Ordner", str(b.path.parent)),
            info_row("Größe", f"{b.size_mb:.1f} MB"),
            info_row_control("Zuletzt exportiert", fields.exported),
            *([info_row("Beschreibung", export_truncated(desc))] if desc else []),
        ],
        spacing=8,
        scroll=ft.ScrollMode.AUTO,
        height=body_h,
        expand=True,
    )


def build_cover(b: Book) -> ft.Column:
    """Covervorschau mit Größen- und Sprachangabe."""
    return ft.Column(
        [
            ft.Container(
                width=220,
                height=330,
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                border_radius=12,
                content=(
                    ft.Image(src=b.cover_src, fit=ft.BoxFit.COVER, expand=True, cache_width=400)
                    if b.has_cover
                    else ft.Container(
                        bgcolor=ft.Colors.with_opacity(0.08, ft.Colors.ON_SURFACE),
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(ft.Icons.BOOK, size=64),
                    )
                ),
            ),
            ft.Text(
                f"{b.size_mb:.1f} MB · {b.language.upper()}",
                size=11,
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
        ],
        spacing=8,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )


def build_button_row(actions: DetailActions) -> ft.Row:
    """Aktionsleiste als explizite Reihe (kein Umbruch wie in ``actions``)."""
    return ft.Row(
        [
            ft.TextButton(
                "Löschen",
                icon=ft.Icons.DELETE_OUTLINE,
                on_click=actions.delete,
                style=ft.ButtonStyle(color=ft.Colors.ERROR),
            ),
            ft.Container(expand=True),
            ft.TextButton("Zurück", icon=ft.Icons.ARROW_BACK, on_click=actions.close),
            ft.OutlinedButton("Exportieren …", icon=ft.Icons.DOWNLOAD, on_click=actions.export),
            ft.FilledTonalButton("Lesen", icon=ft.Icons.MENU_BOOK, on_click=actions.read),
            ft.FilledButton(
                "Speichern",
                icon=ft.Icons.SAVE,
                tooltip="Speichern (Strg+S)",
                on_click=actions.save,
            ),
        ],
        spacing=8,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )


def build_dialog(
    b: Book,
    cover_col: ft.Column,
    details: ft.Column,
    button_row: ft.Row,
    *,
    on_dismiss: Callable,
    on_escape: Callable,
) -> ft.AlertDialog:
    """Setzt Cover, Details und Aktionsleiste zum modalen Dialog zusammen."""
    return ft.AlertDialog(
        modal=True,
        title=ft.Text(b.title, size=18, weight=ft.FontWeight.BOLD),
        content=ft.Container(
            width=920,
            content=ft.Column(
                [
                    ft.Row(
                        [cover_col, ft.Container(width=24), details],
                        vertical_alignment=ft.CrossAxisAlignment.START,
                        spacing=0,
                    ),
                    button_row,
                ],
                spacing=14,
            ),
        ),
        on_dismiss=lambda e: on_dismiss(),
        data={"esc": on_escape},
    )
