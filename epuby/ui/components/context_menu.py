"""Rechtsklick-Menü für Kacheln und Zeilen (nativer ft.ContextMenu).

Die Scope-Regel (Einzelbuch oder gesamte Auswahl) entscheidet der Aufrufer
(LibraryView); dieses Modul liefert nur die Menüstruktur und die Browser-Suche.
"""

from __future__ import annotations

import webbrowser
from collections.abc import Callable
from urllib.parse import quote_plus

import flet as ft

from epuby.core.library import Book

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
    content: ft.Control,
    book: Book,
    *,
    on_export: Callable[[Book], None],
    on_delete: Callable[[Book], None],
    on_edit: Callable[[Book], None],
) -> ft.Control:
    """Wrappt eine Kachel/Zeile in ein Rechtsklick-Menü.

    ``on_export``/``on_delete``/``on_edit`` bekommen das angeklickte Buch und
    werden vom Aufrufer auf die Auswahl erweitert, wenn das Buch dazugehört.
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
            "Serie/Tags bearbeiten …",
            icon=ft.Icons.EDIT,
            on_click=lambda e: on_edit(book),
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
    return ft.ContextMenu(
        content=content,
        secondary_items=items,
        secondary_trigger=ft.ContextMenuTrigger.DOWN,
    )
