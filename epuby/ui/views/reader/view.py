"""Leseansicht: Fassade aus Layout, Darstellung, Tastatur und Navigation."""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from epuby.core.library import Book
from epuby.core.reader import EpubReader
from epuby.ui.context import AppContext
from epuby.ui.theme import reader_palette
from epuby.ui.views.reader.appearance import ReaderAppearanceMixin
from epuby.ui.views.reader.constants import (
    DEFAULT_VIEWPORT,
    DEFAULT_WIDTH,
    SCHEMES,
    clamp_width,
)
from epuby.ui.views.reader.layout import ReaderLayoutMixin
from epuby.ui.views.reader.reading import ReaderReadingMixin
from epuby.ui.views.reader.zen import ReaderZenMixin


class ReaderView(
    ReaderLayoutMixin,
    ReaderAppearanceMixin,
    ReaderZenMixin,
    ReaderReadingMixin,
):
    """Eigenständige Leseansicht mit Kapitelwahl, Lesedesign und Leseposition."""

    def __init__(self, ctx: AppContext, book: Book, on_close: Callable[[], None]) -> None:
        self.ctx = ctx
        self.page = ctx.page
        self.book = book
        self.on_close = on_close
        self.reader = EpubReader(book.path, ctx.lib.data_dir)
        self.chapters = self.reader.chapters

        settings = self._load_settings()
        position = ctx.lib.repo.get_reading_position(book.id)
        start = self.reader.first_content_index()
        restore = 0
        if position and 0 <= int(position["chapter"]) < len(self.chapters):
            start = int(position["chapter"])
            restore = max(0, int(position["page"]))
        self.state = {
            "idx": start,
            "font": settings["font"],
            "width": settings["width"],
            "scheme": settings["scheme"],
            "temperature": settings["temperature"],
            "page": restore,
            "pages": 1,
            "zen": False,
            "closed": False,
        }
        self.viewport = DEFAULT_VIEWPORT
        self.extent = 0.0
        self.content_height = 0.0
        self.page_counts = [1] * len(self.chapters)
        self.measured = [False] * len(self.chapters)
        self._loading_chapter = False
        self._load_token = 0
        self._pending_last_page = False
        self._scroll_generation = 0
        self._syncing = False
        self._fullscreen_before = False
        self.palette = reader_palette(self.state["scheme"], self.state["temperature"])
        self._build()
        self._apply_palette()
        self._go(start, page=restore, initial=True)
        self._prev_keyboard = getattr(self.page, "on_keyboard_event", None)
        self.page.on_keyboard_event = self._on_keyboard

    # ---------------------------------------------------------- Einstellungen

    def _load_settings(self) -> dict:
        repo = self.ctx.lib.repo
        scheme = repo.get_setting("reader.scheme")
        if scheme not in SCHEMES:
            dark = getattr(self.page, "theme_mode", None) == ft.ThemeMode.DARK
            scheme = "dunkel" if dark else "hell"
        try:
            temperature = max(-1.0, min(1.0, float(repo.get_setting("reader.temperature", "0"))))
        except ValueError:
            temperature = 0.0
        try:
            font = int(repo.get_setting("reader.font_size", "16"))
        except ValueError:
            font = 16
        try:
            width = int(repo.get_setting("reader.line_width", str(DEFAULT_WIDTH)))
        except ValueError:
            width = DEFAULT_WIDTH
        return {
            "scheme": scheme,
            "temperature": temperature,
            "font": max(12, min(28, font)),
            "width": clamp_width(width),
        }


def open_reader(ctx: AppContext, b: Book, on_close: Callable[[], None] | None = None) -> None:
    """Öffnet den Reader als eigene Ansicht (Rückweg über ``on_close``)."""
    view = ReaderView(ctx, b, on_close or (lambda: None))
    if not view.chapters:
        ctx.snack("Keine lesbaren Kapitel im EPUB gefunden.")
        return
    page = ctx.page
    page.appbar = view.appbar
    page.controls.clear()
    page.add(view.control)
    page.update()
