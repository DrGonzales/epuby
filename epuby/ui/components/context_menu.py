"""Rechtsklick-Menü für Kacheln (nativer ft.ContextMenu).

Die Scope-Regel (Einzelbuch oder gesamte Auswahl) entscheidet der Aufrufer
(LibraryView); dieses Modul liefert nur die Menüstruktur und die Browser-Suche.
"""

from __future__ import annotations

import webbrowser
from collections.abc import Callable
from urllib.parse import quote_plus

import flet as ft

from epuby.core.library import Book
from epuby.ui.components.books import BookItem

SEARCH_URL = "https://www.google.com/search?q={query}"


def search_url(term: str) -> str:
    """Google-Such-URL mit URL-quotiertem Begriff."""
    return SEARCH_URL.format(query=quote_plus(term.strip()))


def open_internet_search(term: str) -> str:
    """Öffnet die Suche im System-Browser und liefert die URL (testbar)."""
    url = search_url(term)
    webbrowser.open(url)
    return url


def book_context_menu(
    item: BookItem | ft.Control,
    book: Book,
    *,
    page: ft.Page | None = None,
    on_export: Callable[[Book], object],
    on_delete: Callable[[Book], None],
    on_edit: Callable[[Book], None],
    on_collect: Callable[[Book], None] | None = None,
) -> ft.Control:
    """Wrappt eine Kachel in ein Rechtsklick-Menü mit getrennten Taps.

    ``on_export``/``on_delete``/``on_edit``/``on_collect`` bekommen das
    angeklickte Buch und werden vom Aufrufer auf die Auswahl erweitert, wenn
    das Buch dazugehört. Der Primärtap kommt aus dem ``BookItem``; der
    Sekundärtap öffnet nur das Menü an der Zeigerposition und ändert nie die
    Auswahl.
    """
    items = [
        ft.PopupMenuItem(
            "Exportieren …",
            icon=ft.Icons.DOWNLOAD,
            on_click=lambda e: on_export(book),
        ),
        ft.PopupMenuItem(
            "Löschen …",
            icon=ft.Icons.DELETE_OUTLINE,
            on_click=lambda e: on_delete(book),
        ),
        ft.PopupMenuItem(
            "Metadaten bearbeiten …",
            icon=ft.Icons.EDIT,
            on_click=lambda e: on_edit(book),
        ),
        ft.PopupMenuItem(
            "Zu Sammlung hinzufügen …",
            icon=ft.Icons.COLLECTIONS_BOOKMARK,
            on_click=lambda e: on_collect(book) if on_collect is not None else None,
        ),
        ft.PopupMenuItem(
            "Internet-Suche: Titel",
            icon=ft.Icons.SEARCH,
            on_click=lambda e: open_internet_search(book.title),
        ),
        ft.PopupMenuItem(
            "Internet-Suche: Autor",
            icon=ft.Icons.PERSON_SEARCH,
            on_click=lambda e: open_internet_search(book.authors_text),
        ),
    ]

    if isinstance(item, BookItem):
        control, primary = item.control, item.on_primary
    else:
        control, primary = item, None

    menu: ft.ContextMenu | None = None

    def open_secondary(e) -> None:
        if menu is None:
            return
        target_page = page or getattr(getattr(e, "control", None), "page", None)
        target_page = target_page or getattr(control, "page", None)
        if target_page is None:
            return
        target_page.run_task(menu.open, global_position=getattr(e, "global_position", None))

    detector = ft.GestureDetector(
        content=control,
        on_tap=(lambda e: primary()) if primary is not None else None,
        on_secondary_tap_up=open_secondary,
    )
    menu = ft.ContextMenu(
        content=detector,
        items=items,
        secondary_trigger=None,
    )
    return menu
