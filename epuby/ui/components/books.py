"""Cover-Widget, Raster-Karte und Listen-Zeile für ein Buch."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import flet as ft

from epuby.core.library import Book
from epuby.ui.theme import SEED


def _update(control: ft.Control) -> None:
    """Update nur, wenn der Control am Page-Baum hängt (headless-tolerant)."""
    if getattr(control, "parent", None) is not None:
        control.update()


@dataclass
class BookItem:
    """Gerenderte Kachel/Zeile samt Handle für gezielte Auswahl-Updates.

    Die Checkbox existiert dauerhaft (im Raster/der Zeile nur sichtbar im
    Auswahl-Modus), damit das Umschalten des Modus ohne Neuaufbau der Ansicht
    funktioniert.
    """

    control: ft.Control
    checkbox: ft.Checkbox | None
    on_primary: Callable[[], None]
    checkbox_host: ft.Container | None = None
    select_mode: bool = False

    def set_selected(self, selected: bool, *, update: bool = True) -> bool:
        """Setzt den Checkbox-Zustand; liefert True, wenn sich etwas änderte."""
        if self.checkbox is None or self.checkbox.value == selected:
            return False
        self.checkbox.value = selected
        if update:
            _update(self.checkbox)
        return True

    def set_select_mode(self, select_mode: bool, *, update: bool = True) -> bool:
        """Blendet die Checkbox ein/aus; liefert True bei sichtbarer Änderung."""
        self.select_mode = select_mode
        if self.checkbox_host is None or self.checkbox_host.visible == select_mode:
            return False
        self.checkbox_host.visible = select_mode
        if update:
            _update(self.checkbox_host)
        return True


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


def book_card(
    b: Book,
    on_open: Callable[[Book], None],
    on_toggle: Callable[[Book], object] | None = None,
    select_mode: bool = False,
    selected: bool = False,
) -> BookItem:
    # Cover expand=True + fester Textblock: Text läuft nie über die Kachelränder,
    # auch wenn die Spalten schmaler werden (Todo 6/7).
    # STRETCH: Cover füllt die Kachelbreite, Bild sitzt zentriert (nicht linksbündig).
    cover: ft.Control = cover_widget(b)
    checkbox: ft.Checkbox | None = None
    checkbox_host: ft.Container | None = None
    if on_toggle is not None:
        checkbox = ft.Checkbox(
            value=selected,
            on_change=lambda e: on_toggle(b),
        )
        # Checkbox als Overlay oben rechts; Tap auf die Kachel toggelt ebenfalls.
        # Im Normalmodus ausgeblendet, damit der Moduswechsel ohne Neuaufbau geht.
        checkbox_host = ft.Container(top=8, right=8, content=checkbox, visible=select_mode)
        cover = ft.Stack([cover_widget(b), checkbox_host], expand=True)

    item_ref: BookItem | None = None

    def on_primary() -> None:
        if item_ref is not None and item_ref.select_mode and on_toggle is not None:
            on_toggle(b)
        else:
            on_open(b)

    control = ft.Card(
        elevation=2,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        content=ft.Column(
            [
                cover,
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
    )
    item_ref = BookItem(
        control=control,
        checkbox=checkbox,
        on_primary=on_primary,
        checkbox_host=checkbox_host,
        select_mode=select_mode,
    )
    return item_ref


def book_row(
    b: Book,
    on_open: Callable[[Book], None],
    on_read: Callable[[Book], None],
    on_export: Callable[[Book], None],
    on_toggle: Callable[[Book], object] | None = None,
    select_mode: bool = False,
    selected: bool = False,
) -> BookItem:
    cover = (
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
    leading: ft.Control = cover
    checkbox: ft.Checkbox | None = None
    checkbox_host: ft.Container | None = None
    if on_toggle is not None:
        checkbox = ft.Checkbox(
            value=selected,
            on_change=lambda e: on_toggle(b),
        )
        # Im Normalmodus ausgeblendet (kein Platzverbrauch), damit der
        # Moduswechsel ohne Neuaufbau der Zeilen auskommt.
        checkbox_host = ft.Container(
            content=checkbox,
            visible=select_mode,
            padding=ft.Padding.only(right=8),
        )
        leading = ft.Row([checkbox_host, cover], spacing=0, tight=True)

    item_ref: BookItem | None = None

    def on_primary() -> None:
        if item_ref is not None and item_ref.select_mode and on_toggle is not None:
            on_toggle(b)
        else:
            on_open(b)

    control = ft.ListTile(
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
    )
    item_ref = BookItem(
        control=control,
        checkbox=checkbox,
        on_primary=on_primary,
        checkbox_host=checkbox_host,
        select_mode=select_mode,
    )
    return item_ref
