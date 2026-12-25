"""Auswahl, Tastenkürzel und Kachel-Synchronisation der Bibliothek."""

from __future__ import annotations

import asyncio

import flet as ft

from epuby.core.library import Book
from epuby.ui.components.books import BookItem
from epuby.ui.components.context_menu import book_context_menu
from epuby.ui.selection import SelectionState, resolve_primary
from epuby.ui.shortcuts import handle_dialog_escape, is_dialog_open, matches
from epuby.ui.views.library import common


class LibrarySelectionMixin:
    """Tastatur- und Mehrfachauswahl ohne Bearbeitungsmodus."""

    def _on_search_focus(self, e=None) -> None:
        self._search_focused = True
        self.reset_modifiers()

    def _on_search_blur(self, e=None) -> None:
        self._search_focused = False
        self.focus_modifiers()

    def reset_modifiers(self) -> None:
        """Setzt Modifier- und Doppelklick-Zustand an Fokus-/Dialoggrenzen zurück."""
        self.modifiers.reset()
        self.double_click.reset()

    def focus_modifiers(self) -> None:
        """Holt den Fokus für den Modifier-Begleiter zurück (Task, headless-tolerant)."""
        self.modifier_tracker.focus(self.ctx.page)

    async def _focus_search_async(self) -> None:
        await self.search.focus()

    def _focus_search(self) -> None:
        run_task = getattr(self.ctx.page, "run_task", None)
        if callable(run_task):
            run_task(self._focus_search_async)

    def _run_async(self, handler, *args) -> None:
        run_task = getattr(self.ctx.page, "run_task", None)
        if callable(run_task):
            run_task(handler, *args)

    def on_keyboard(self, e) -> None:
        """Verarbeitet Tastenkürzel der Bibliothek samt Kontextschutz."""
        if handle_dialog_escape(self.ctx.page, e):
            self.reset_modifiers()
            return
        if is_dialog_open(self.ctx.page):
            self.reset_modifiers()
            return
        if self._search_focused:
            self.reset_modifiers()
            if matches(e, "Strg+F"):
                self._focus_search()
            return
        # Page-Key-Down liefert Modifier-Flags; korrigiert verlorene Key-Ups.
        self.modifier_tracker.sync(e)
        if matches(e, "Strg+F"):
            self._focus_search()
        elif matches(e, "Strg+I"):
            self._run_async(self._import_clicked, None)
        elif matches(e, "Strg+A"):
            self.select_all_visible()
        elif matches(e, "Esc"):
            if self.state["selected"]:
                self.clear_selection()
        elif matches(e, "Strg+E"):
            if self.state["selected"]:
                self._run_async(self._export_selected, None)
        elif matches(e, "Entf") or matches(e, "Backspace"):
            if self.state["selected"]:
                self._delete_selected(None)
        elif matches(e, "Enter"):
            books = self._selected_books()
            if len(books) == 1:
                self.reset_modifiers()
                self.on_open_detail(books[0])

    async def _on_search(self, e) -> None:
        # Debounce: erst 250 ms nach dem letzten Tastendruck suchen
        self.state["seq"] += 1
        seq = self.state["seq"]
        self.state["query"] = e.control.value
        await asyncio.sleep(0.25)
        if seq == self.state["seq"]:
            self.refresh_filters()
            self.refresh(reset_selection_on_count_change=True)

    def _set_filter(self, key: str, value: str) -> None:
        self.state[key] = value
        self.refresh_filters()
        self.refresh(reset_selection_on_count_change=key != "sort")

    # ---------------------------------------------------------- Auswahl

    def _selection_state(self) -> SelectionState:
        """Sicht auf den Auswahlzustand; teilt die ID-Menge mit ``state``."""
        return SelectionState(selected=self.state["selected"], anchor_id=self.state["anchor_id"])

    def _handle_primary(self, b: Book, *, now: float | None = None) -> None:
        """Primärklick: Einfach-/Strg-/Shift-Auswahl oder Doppelklick für Detail."""
        selection = self._selection_state()
        before = set(selection.selected)
        visible_ids = list(self._items)
        if not visible_ids:
            visible_ids = [book.id for book in self._shown_books()]
        should_open = resolve_primary(
            selection,
            b.id,
            visible_ids,
            self.modifiers,
            self.double_click,
            self._clock() if now is None else now,
        )
        self.state["anchor_id"] = selection.anchor_id
        if selection.selected != before:
            self._sync_selection_ui(before)
        if should_open:
            self.reset_modifiers()
            self.on_open_detail(b)

    def _toggle_selection(self, b: Book) -> bool:
        """Schaltet ein Buch um und setzt den Anker (Strg-Klick-Helfer)."""
        selection = self._selection_state()
        before = set(selection.selected)
        is_selected = selection.toggle(b.id)
        self.state["anchor_id"] = selection.anchor_id
        self._sync_selection_ui(before)
        return is_selected

    def _sync_selection_ui(self, before_ids: set[int]) -> None:
        """Aktualisiert betroffene Kacheln (gebündelt) sowie die Auswahl-Leiste."""
        selected = self.state["selected"]
        changed: list[ft.Control] = []
        for book_id in before_ids ^ selected:
            item = self._items.get(book_id)
            if item is None:
                continue
            if item.set_selected(book_id in selected, update=False):
                changed.append(item.control)
        if len(changed) == 1:
            common._update(changed[0])
        elif changed:
            common._update(self.grid)
        self._refresh_selection_bar()

    def select_all_visible(self) -> None:
        visible_ids = list(self._items)
        if not visible_ids:
            visible_ids = [b.id for b in self._shown_books()]
        selection = self._selection_state()
        before = set(selection.selected)
        selection.select_many(visible_ids)
        self._sync_selection_ui(before)

    def clear_selection(self) -> None:
        selection = self._selection_state()
        before = set(selection.selected)
        selection.clear()
        self.state["anchor_id"] = selection.anchor_id
        self._sync_selection_ui(before)

    def _update_items(self) -> None:
        """Aktualisiert nur die Rasteransicht gebündelt."""
        common._update(self.grid)

    def _selected_books(self) -> list[Book]:
        """Frische Book-Objekte der Auswahl (DB ist Quelle der Wahrheit)."""
        ids = self.state["selected"]
        return [b for b in self.lib.books() if b.id in ids]

    def _context_books(self, b: Book) -> list[Book]:
        """Scope beim Klick: Auswahl, wenn das angeklickte Buch dazugehört."""
        if b.id in self.state["selected"]:
            books = self._selected_books()
            if books:
                return books
        return [b]

    def _edit_context(self, b: Book) -> None:
        books = self._context_books(b)
        if len(books) > 1:
            self._edit_books(books)
        else:
            self.on_open_detail(books[0] if books else b)

    def _menu_for(self, item: BookItem, b: Book) -> ft.Control:
        """Rechtsklick-Menü; Scope wird erst beim Klick aus der Auswahl gelöst."""
        return book_context_menu(
            item,
            b,
            page=self.ctx.page,
            on_export=lambda book: self._export_books(self._context_books(b)),
            on_delete=lambda book: self._delete_books(self._context_books(b)),
            on_edit=lambda book: self._edit_context(b),
            on_collect=lambda book: self._assign_collections(self._context_books(book)),
        )

    def _refresh_selection_bar(self, *, update: bool = True) -> None:
        n = len(self.state["selected"])
        self.selection_count.value = f"{n} ausgewählt"
        self.selection_bar.visible = n > 0
        self.toolbar.visible = True
        for btn in (self.export_sel_btn, self.edit_sel_btn, self.delete_sel_btn):
            btn.disabled = n == 0
        if update:
            # Ein Patch für Sichtbarkeit + Anzahl + Schaltflächen.
            common._update(self.selection_bar)
