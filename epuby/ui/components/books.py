"""Cover-Widget, Raster-Karte und Listen-Zeile für ein Buch."""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from epuby.core.library import Book
from epuby.ui.theme import SEED


def cover_widget(b: Book, height: float | None = None) -> ft.Control:
    """Cover-Anzeige; ohne feste Höhe füllt sie den verfügbaren Platz (expand)."""
    radius = ft.BorderRadius(top_left=12, top_right=12, bottom_left=0, bottom_right=0)
    if b.has_cover:
        return ft.Container(
            height=height,
            expand=height is None,
            alignment=ft.Alignment.CENTER,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            border_radius=radius,
            content=ft.Image(src=b.cover_src, fit=ft.BoxFit.COVER, expand=True, cache_width=400),
        )
    return ft.Container(
        height=height,
        expand=height is None,
        bgcolor=ft.Colors.with_opacity(0.08, ft.Colors.ON_SURFACE),
        alignment=ft.Alignment.CENTER,
        border_radius=radius,
        content=ft.Icon(ft.Icons.BOOK, size=52, color=ft.Colors.ON_SURFACE_VARIANT),
    )


def book_card(b: Book, on_open: Callable[[Book], None]) -> ft.Control:
    # Cover expand=True + fester Textblock: Text läuft nie über die Kachelränder,
    # auch wenn die Spalten schmaler werden (Todo 6/7).
    # STRETCH: Cover füllt die Kachelbreite, Bild sitzt zentriert (nicht linksbündig).
    return ft.GestureDetector(
        on_tap=lambda e: on_open(b),
        content=ft.Card(
            elevation=2,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            content=ft.Column(
                [
                    cover_widget(b),
                    ft.Container(
                        padding=14,
                        content=ft.Column(
                            [
                                ft.Text(
                                    b.title,
                                    size=14,
                                    weight=ft.FontWeight.W_600,
                                    max_lines=2,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                                ft.Text(
                                    b.authors_text,
                                    size=12,
                                    color=ft.Colors.ON_SURFACE_VARIANT,
                                    max_lines=1,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                                ft.Row(
                                    [
                                        ft.Container(
                                            content=ft.Text(b.language.upper(), size=10),
                                            bgcolor=ft.Colors.with_opacity(0.15, SEED),
                                            padding=ft.Padding.symmetric(horizontal=6, vertical=1),
                                            border_radius=6,
                                        ),
                                        ft.Text(
                                            b.year,
                                            size=11,
                                            color=ft.Colors.ON_SURFACE_VARIANT,
                                            expand=True,
                                            max_lines=1,
                                            overflow=ft.TextOverflow.ELLIPSIS,
                                            text_align=ft.TextAlign.RIGHT,
                                        ),
                                    ],
                                    spacing=6,
                                ),
                            ],
                            spacing=6,
                        ),
                    ),
                ],
                spacing=0,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
        ),
    )


def book_row(
    b: Book,
    on_open: Callable[[Book], None],
    on_read: Callable[[Book], None],
    on_export: Callable[[Book], None],
) -> ft.Control:
    leading = (
        ft.Image(
            src=b.cover_src,
            width=56,
            height=84,
            fit=ft.BoxFit.COVER,
            border_radius=8,
            cache_width=120,
        )
        if b.has_cover
        else ft.Icon(ft.Icons.BOOK, size=44)
    )
    return ft.ListTile(
        leading=leading,
        content_padding=ft.Padding.symmetric(horizontal=12, vertical=6),
        title=ft.Text(b.title, size=14, weight=ft.FontWeight.W_600),
        subtitle=ft.Text(f"{b.authors_text} · {b.language.upper()} · {b.year}", size=12),
        trailing=ft.Row(
            [
                ft.Text(f"{b.size_mb:.1f} MB", size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.IconButton(ft.Icons.MENU_BOOK, tooltip="Lesen", on_click=lambda e: on_read(b)),
                ft.IconButton(
                    ft.Icons.DOWNLOAD, tooltip="Exportieren …", on_click=lambda e: on_export(b)
                ),
            ],
            spacing=4,
            tight=True,
        ),
        on_click=lambda e: on_open(b),
    )
