"""Bibliotheks-Ansicht: Fassade für Aufbau, Auswahl, Aktionen und Refresh.

Mehrfachauswahl ohne Modus: Umrandung an Kacheln, Auswahl-Leiste unter der
stets sichtbaren Toolbar; ändern Suche oder Filter die Anzahl der sichtbaren
Bücher, werden Auswahl und Anker verworfen.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable

import flet as ft

from epuby.core.library import Book
from epuby.ui.components.books import BookItem, book_card
from epuby.ui.components.modifiers import ModifierTracker
from epuby.ui.context import AppContext
from epuby.ui.selection import DoubleClickTracker, ModifierState
from epuby.ui.views.library import common
from epuby.ui.views.library.actions import LibraryActionsMixin
from epuby.ui.views.library.importing import LibraryImportMixin
from epuby.ui.views.library.layout import LibraryLayoutMixin
from epuby.ui.views.library.selection import LibrarySelectionMixin

log = logging.getLogger(__name__)


class LibraryView(
    LibraryLayoutMixin,
    LibrarySelectionMixin,
    LibraryImportMixin,
    LibraryActionsMixin,
):
    """Rasteransicht der Sammlung mit Suche, Filtern und Auswahl."""

    def __init__(
        self,
        ctx: AppContext,
        on_open_detail: Callable[[Book], None],
        *,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.ctx = ctx
        self.lib = ctx.lib
        self.on_open_detail = on_open_detail
        self._clock = clock or time.monotonic
        self.modifiers = ModifierState()
        self.modifier_tracker = ModifierTracker(self.modifiers)
        self.double_click = DoubleClickTracker()
        self.state = {
            "query": "",
            "author": "",
            "language": "",
            "collection": "",
            "sort": "title",
            "seq": 0,
            "selected": set(),
            "anchor_id": None,
        }
        self.total_covers = self.lib.repo.covers_count()
        self._search_focused = False
        self._items: dict[int, BookItem] = {}
        self._card_cache: dict[int, tuple[tuple, BookItem, ft.Control]] = {}
        self._build()

    # ------------------------------------------------------------- Aufbau

    def _collection_id(self) -> int | None:
        raw = self.state.get("collection") or ""
        if not raw:
            return None
        try:
            return int(raw)
        except (TypeError, ValueError):
            return None

    def refresh_filters(self) -> None:
        query = self.state["query"]
        author = self.state["author"]
        language = self.state["language"]
        collections = self.lib.repo.list_collections()
        valid_ids = {str(c["id"]) for c in collections}
        if self.state["collection"] not in valid_ids:
            self.state["collection"] = ""
        self.collection_dd.value = self.state["collection"]
        collection_id = self._collection_id()

        self.collection_dd.options = self._collection_options(
            self.lib.repo.collection_counts(query, author, language),
            self.state["collection"],
            self.lib.repo.count_matching(query, author, language),
        )
        self.author_dd.options = self._options(
            self.lib.repo.author_counts(query, language, collection_id),
            author,
            self.lib.repo.count_matching(query, "", language, collection_id),
        )
        self.lang_dd.options = self._options(
            self.lib.repo.language_counts(query, author, collection_id),
            language,
            self.lib.repo.count_matching(query, author, "", collection_id),
        )
        common._update(self.collection_dd)
        common._update(self.author_dd)
        common._update(self.lang_dd)

    def invalidate_cards(self) -> None:
        """Leert den Kachel-Cache (z. B. nach Wiederherstellung einer Sicherung)."""
        self._card_cache.clear()

    @staticmethod
    def _book_signature(b: Book) -> tuple:
        """Vergleichsschlüssel für die Wiederverwendung einer Kachel."""
        return (
            b.title,
            tuple(b.authors),
            b.author_sort,
            b.series,
            tuple(b.tags),
            b.language,
            tuple(b.publisher),
            b.pubdate,
            tuple((i.get("scheme", ""), i.get("value", "")) for i in b.identifiers),
            b.description,
            b.rating,
            b.file_hash,
            b.file_size,
            b.cover_src,
            b.last_exported,
            b.path,
        )

    def _shown_books(self) -> list[Book]:
        return self.lib.books(
            self.state["query"],
            self.state["author"],
            self.state["language"],
            self.state["sort"],
            self._collection_id(),
        )

    def refresh(self, *, reset_selection_on_count_change: bool = False) -> None:
        shown = self._shown_books()
        if reset_selection_on_count_change and len(shown) != len(self._items):
            selection = self._selection_state()
            selection.clear()
            self.state["anchor_id"] = selection.anchor_id
        # Auswahl und Anker prunen: nur die tatsächlich betroffenen IDs prüfen.
        selection = self._selection_state()
        tracked = set(self.state["selected"])
        if self.state["anchor_id"] is not None:
            tracked.add(self.state["anchor_id"])
        if tracked:
            existing_ids = self.lib.repo.existing_book_ids(tracked)
            selection.prune(existing_ids)
            self.state["anchor_id"] = selection.anchor_id
        selected = self.state["selected"]
        # Unveränderte Kacheln samt Kontextmenü wiederverwenden; nur neue oder
        # inhaltlich geänderte Bücher werden neu aufgebaut.
        items: dict[int, BookItem] = {}
        grid_controls: list[ft.Control] = []
        for b in shown:
            signature = self._book_signature(b)
            cached = self._card_cache.get(b.id)
            if cached is None or cached[0] != signature:
                item = book_card(
                    b,
                    self.on_open_detail,
                    on_primary=self._handle_primary,
                    selected=b.id in selected,
                )
                cached = (signature, item, self._menu_for(item, b))
                self._card_cache[b.id] = cached
            else:
                item = cached[1]
                item.set_selected(b.id in selected, update=False)
            items[b.id] = item
            grid_controls.append(cached[2])
        self.grid.controls = grid_controls
        self._items = items
        self._refresh_selection_bar(update=False)
        common._update(self.content)
        common._update(self.selection_bar)
        self.status.value = (
            f"{len(shown)} von {self.lib.repo.count()} Büchern · "
            f"{self.total_covers} Cover · FTS5-Suche aktiv"
        )
        common._update(self.status)
