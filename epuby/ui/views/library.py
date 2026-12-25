"""Bibliotheks-Ansicht: Toolbar (Suche/Filter/Sortierung), Cover-Raster, Statuszeile.

Mehrfachauswahl ohne Modus: Umrandung an Kacheln, Auswahl-Leiste unter der
stets sichtbaren Toolbar; ändern Suche oder Filter die Anzahl der sichtbaren
Bücher, werden Auswahl und Anker verworfen.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import flet as ft

from epuby.core.authors import format_authors, parse_authors
from epuby.core.library import Book, import_csv
from epuby.ui.components.author_rename import open_author_rename_dialog
from epuby.ui.components.books import BookItem, book_card
from epuby.ui.components.collections import (
    open_assign_collections_dialog,
    open_manage_collections_dialog,
)
from epuby.ui.components.context_menu import book_context_menu
from epuby.ui.components.modifiers import ModifierTracker
from epuby.ui.context import AppContext
from epuby.ui.selection import DoubleClickTracker, ModifierState, SelectionState, resolve_primary
from epuby.ui.shortcuts import handle_dialog_escape, is_dialog_open, matches

log = logging.getLogger(__name__)


def _update(control: ft.Control) -> None:
    """Update nur, wenn der Control am Page-Baum hängt (headless-tolerant)."""
    if control.parent is not None:
        control.update()


class LibraryView:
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

    def _build(self) -> None:
        self.search = ft.TextField(
            hint_text="Volltextsuche (FTS5): Titel, Autor, Verlag, Beschreibung …",
            prefix_icon=ft.Icons.SEARCH,
            expand=True,
            dense=True,
            border=ft.OutlineInputBorder(border_radius=12),
            on_change=self._on_search,
            on_focus=self._on_search_focus,
            on_blur=self._on_search_blur,
        )
        self.collection_dd = ft.Dropdown(
            label="Sammlung",
            width=170,
            dense=True,
            border=ft.OutlineInputBorder(border_radius=12),
            value="",
            options=self._collection_options(
                self.lib.repo.collection_counts(), "", self.lib.repo.count_matching()
            ),
            on_select=lambda e: self._set_filter("collection", e.control.value),
        )
        self.author_dd = self._dropdown(
            "Autor",
            self.lib.repo.author_counts(),
            "author",
            total=self.lib.repo.count_matching(),
        )
        self.lang_dd = self._dropdown(
            "Sprache",
            self.lib.repo.language_counts(),
            "language",
            width=130,
            total=self.lib.repo.count_matching(),
        )
        self.sort_dd = ft.Dropdown(
            label="Sortierung",
            width=150,
            dense=True,
            border=ft.OutlineInputBorder(border_radius=12),
            value="title",
            options=[
                ft.dropdown.Option("title", "Titel A–Z"),
                ft.dropdown.Option("author", "Autor A–Z"),
                ft.dropdown.Option("year", "Jahr (neueste)"),
            ],
            on_select=lambda e: self._set_filter("sort", e.control.value),
        )
        self.import_btn = ft.IconButton(
            ft.Icons.UPLOAD_FILE,
            tooltip="Importieren … (Strg+I)",
            on_click=self._import_clicked,
        )
        self.author_rename_btn = ft.IconButton(
            ft.Icons.MANAGE_ACCOUNTS,
            tooltip="Autor:innen-Namen vereinheitlichen …",
            on_click=self._open_author_rename,
        )
        self.collections_btn = ft.IconButton(
            ft.Icons.COLLECTIONS_BOOKMARK,
            tooltip="Sammlungen verwalten …",
            on_click=self._open_collections_dialog,
        )
        self.toolbar = ft.Container(
            padding=ft.Padding(left=20, right=20, top=16, bottom=6),
            content=ft.Row(
                [
                    self.search,
                    self.collection_dd,
                    self.author_dd,
                    self.lang_dd,
                    self.sort_dd,
                    self.author_rename_btn,
                    self.collections_btn,
                ],
                spacing=10,
            ),
        )

        # Auswahl-Leiste (erscheint zusätzlich unter der sichtbaren Toolbar)
        self.selection_count = ft.Text("0 ausgewählt", size=13, weight=ft.FontWeight.W_600)
        self.export_sel_btn = ft.FilledTonalButton(
            "Exportieren …",
            icon=ft.Icons.DOWNLOAD,
            tooltip="Auswahl exportieren (Strg+E)",
            disabled=True,
            on_click=self._export_selected,
        )
        self.edit_sel_btn = ft.OutlinedButton(
            "Bearbeiten", icon=ft.Icons.EDIT, disabled=True, on_click=self._edit_selected
        )
        self.delete_sel_btn = ft.TextButton(
            "Löschen",
            icon=ft.Icons.DELETE_OUTLINE,
            tooltip="Auswahl löschen (Entf)",
            disabled=True,
            style=ft.ButtonStyle(color=ft.Colors.ERROR),
            on_click=self._delete_selected,
        )
        self.selection_bar = ft.Container(
            visible=False,
            padding=ft.Padding(left=20, right=20, top=16, bottom=6),
            content=ft.Row(
                [
                    self.selection_count,
                    ft.Container(width=8),
                    self.export_sel_btn,
                    self.edit_sel_btn,
                    self.delete_sel_btn,
                    ft.Container(expand=True),
                    ft.TextButton(
                        "Alle sichtbaren",
                        tooltip="Alle sichtbaren auswählen (Strg+A)",
                        on_click=lambda e: self.select_all_visible(),
                    ),
                    ft.TextButton(
                        "Aufheben",
                        tooltip="Auswahl aufheben (Esc)",
                        on_click=lambda e: self.clear_selection(),
                    ),
                ],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )
        self.toolbar_area = ft.Column([self.toolbar, self.selection_bar], spacing=0)

        self.grid = ft.GridView(
            expand=True,
            max_extent=230,
            child_aspect_ratio=0.52,
            spacing=22,
            run_spacing=22,
            padding=20,
            build_controls_on_demand=True,
        )
        # 1×1-Begleiter nur für Key-Up/Down der Modifier; kein Umbau der Ansicht.
        self.content = ft.Container(
            expand=True,
            content=ft.Stack([self.grid, self.modifier_tracker.control]),
        )
        self.status = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.footer = ft.Container(
            padding=ft.Padding(left=20, right=20, top=4, bottom=12),
            content=ft.Row(
                [
                    self.status,
                    ft.Container(expand=True),
                    ft.Text(
                        f"DB: {self.lib.data_dir / 'library.db'} · Änderungen werden gespeichert",
                        size=11,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                ]
            ),
        )

    def _dropdown(
        self,
        label: str,
        counts: list[tuple[str, int]],
        key: str,
        width: int = 170,
        total: int = 0,
    ) -> ft.Dropdown:
        return ft.Dropdown(
            label=label,
            width=width,
            dense=True,
            border=ft.OutlineInputBorder(border_radius=12),
            value="",
            options=self._options(counts, "", total),
            on_select=lambda e: self._set_filter(key, e.control.value),
        )

    @staticmethod
    def _options(
        counts: list[tuple[str, int]], selected: str, total: int
    ) -> list[ft.dropdown.Option]:
        """Optionen „Wert (n)“ / „Alle (n)“; gewählter Wert bleibt bei 0 Treffern."""
        options = [ft.dropdown.Option("", f"Alle ({total})")]
        options += [ft.dropdown.Option(value, f"{value} ({n})") for value, n in counts]
        if selected and selected not in {value for value, _ in counts}:
            options.append(ft.dropdown.Option(selected, f"{selected} (0)"))
        return options

    @staticmethod
    def _collection_options(
        counts: list[tuple[int, str, int]], selected: str, total: int
    ) -> list[ft.dropdown.Option]:
        """Optionen „Alle (n)“ und „Name (n)“ mit Sammlungs-ID als Wert."""
        options = [ft.dropdown.Option("", f"Alle ({total})")]
        for collection_id, name, n in counts:
            options.append(ft.dropdown.Option(str(collection_id), f"{name} ({n})"))
        if selected and selected not in {str(cid) for cid, _, _ in counts}:
            options.append(ft.dropdown.Option(selected, f"{selected} (0)"))
        return options

    def _collection_id(self) -> int | None:
        raw = self.state.get("collection") or ""
        if not raw:
            return None
        try:
            return int(raw)
        except (TypeError, ValueError):
            return None

    # ---------------------------------------------------------- Tastenkürzel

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

    # ---------------------------------------------------------- Aktionen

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
            _update(changed[0])
        elif changed:
            _update(self.grid)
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
        _update(self.grid)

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
            _update(self.selection_bar)

    # ---------------------------------------------------------- Import

    @staticmethod
    def _import_start_dir() -> str:
        """Startordner: ``~/epuby/import``, falls vorhanden, sonst Home."""
        candidate = Path.home() / "epuby" / "import"
        return str(candidate if candidate.is_dir() else Path.home())

    async def _import_clicked(self, e) -> None:
        """Import mit Betriebs-Flag; parallele Datenoperationen werden abgelehnt."""
        self.reset_modifiers()
        if not self.ctx.begin_operation("Import"):
            self.ctx.snack("Es läuft bereits eine Datenoperation – bitte warten.")
            return
        try:
            await self._import_flow()
        finally:
            self.ctx.end_operation()

    async def _import_flow(self) -> None:
        """Ordner wählen, EPUBs mit Fortschritt im Worker kopieren, danach indizieren."""
        page = self.ctx.page
        source = await self.ctx.file_picker.get_directory_path(
            dialog_title="EPUB-Ordner wählen",
            initial_directory=self._import_start_dir(),
        )
        if not source:
            return
        source_path = Path(source)
        try:
            total = sum(
                1 for p in source_path.iterdir() if p.is_file() and p.suffix.lower() == ".epub"
            )
        except OSError as exc:
            log.error("Import fehlgeschlagen: %s", exc)
            self.ctx.snack(f"Import fehlgeschlagen: {exc}")
            return
        if total == 0:
            message = "Keine EPUB-Dateien im Ordner gefunden"
            self.ctx.snack(message)
            self._set_status(message)
            return

        self.import_btn.disabled = True
        _update(self.import_btn)
        self._set_status(f"Importiere EPUBs aus {source} …")

        progress = ft.ProgressBar(value=0)
        progress_text = ft.Text(f"0 von {total}")
        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Importiere EPUBs …"),
                content=ft.Column([progress_text, progress], spacing=12, tight=True),
                data={"esc": False},
            )
        )
        active = True
        loop = asyncio.get_running_loop()

        def on_progress(done: int, count: int, entry: dict) -> None:
            def apply() -> None:
                if not active:
                    return
                progress.value = done / count if count else 1.0
                progress_text.value = f"{done} von {count}: {Path(entry['source']).name}"
                _update(progress)
                _update(progress_text)

            loop.call_soon_threadsafe(apply)

        try:
            result = await asyncio.to_thread(
                self.lib.import_books, source_path, self.lib.repo.file_hashes(), on_progress
            )
        except Exception as exc:  # Ordner nicht lesbar o. Ä.
            active = False
            page.pop_dialog()
            log.error("Import fehlgeschlagen: %s", exc)
            self.import_btn.disabled = False
            _update(self.import_btn)
            self.refresh()
            self.ctx.snack(f"Import fehlgeschlagen: {exc}")
            return
        active = False
        page.pop_dialog()
        self.import_btn.disabled = False
        _update(self.import_btn)

        imported = len(result["imported"])
        duplicates = len(result["duplicates"])
        failed = result["failed"]
        if imported or failed:
            self.lib.sync()
            self.total_covers = self.lib.repo.covers_count()
            self.refresh_filters()
            self.refresh()
        else:
            self.refresh()
        message = self._import_message(imported, duplicates, failed)
        self.ctx.snack(message)
        self._set_status(message)
        self._show_import_result(result)

    def _show_import_result(self, result: dict) -> None:
        """Ergebnisdialog mit Liste und speicherbarem CSV-Protokoll (Todo 24)."""
        self.reset_modifiers()
        page = self.ctx.page
        rows = []
        for entry in result.get("entries", []):
            status = entry.get("status", "")
            if status == "importiert":
                icon, color = ft.Icons.CHECK_CIRCLE, ft.Colors.GREEN
                detail = Path(entry["target"]).name if entry.get("target") else ""
            elif status == "dublette":
                icon, color = ft.Icons.CONTENT_COPY, ft.Colors.ON_SURFACE_VARIANT
                detail = entry.get("reason", "")
            else:
                icon, color = ft.Icons.ERROR, ft.Colors.ERROR
                detail = entry.get("reason", "")
            rows.append(
                ft.Row(
                    [
                        ft.Icon(icon, color=color, size=18),
                        ft.Column(
                            [
                                ft.Text(Path(entry["source"]).name, size=13),
                                ft.Text(detail, size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                            ],
                            spacing=2,
                            expand=True,
                        ),
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                )
            )
        summary = self._import_message(
            len(result["imported"]), len(result["duplicates"]), result["failed"]
        )

        async def save_log(e) -> None:
            target = await self.ctx.file_picker.save_file(
                dialog_title="Import-Protokoll speichern …",
                file_name=f"import-{datetime.now():%Y%m%d-%H%M%S}.csv",
                initial_directory=str(self.ctx.cfg.export_dir),
                allowed_extensions=["csv"],
                src_bytes=import_csv(result).encode("utf-8-sig"),
            )
            if target:
                self.ctx.snack(f"Protokoll gespeichert: {target}")

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Import abgeschlossen"),
                content=ft.Container(
                    width=720,
                    content=ft.Column(
                        [
                            ft.Text(summary, size=13, weight=ft.FontWeight.BOLD),
                            ft.Column(rows, spacing=8, scroll=ft.ScrollMode.AUTO, height=360),
                        ],
                        spacing=12,
                        tight=True,
                    ),
                ),
                actions=[
                    ft.OutlinedButton(
                        "Protokoll speichern …",
                        icon=ft.Icons.SAVE_ALT,
                        on_click=save_log,
                    ),
                    ft.FilledButton("Schließen", on_click=lambda e: page.pop_dialog()),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
        )

    @staticmethod
    def _import_message(imported: int, duplicates: int, failed: list[tuple[str, str]]) -> str:
        if not imported and not duplicates and not failed:
            return "Keine EPUB-Dateien im Ordner gefunden"
        parts = [f"{imported} importiert", f"{duplicates} Dubletten übersprungen"]
        if failed:
            failed = list(failed)
            names = ", ".join(name for name, _ in failed[:3])
            suffix = f" (+{len(failed) - 3} weitere)" if len(failed) > 3 else ""
            parts.append(f"{len(failed)} fehlgeschlagen: {names}{suffix}")
        return ", ".join(parts)

    # ---------------------------------------------------------- Export

    async def _export_selected(self, e) -> None:
        self.reset_modifiers()
        await self._export_books(self._selected_books())

    async def _export_books(self, books: list[Book]) -> None:
        """Exportiert die übergebenen Bücher (einzeln per Dialog, sonst Ordner)."""
        if not books:
            return
        if len(books) == 1:
            await self.ctx.export_book(books[0])
            return
        target = await self.ctx.file_picker.get_directory_path(
            dialog_title=f"Zielordner für {len(books)} Bücher wählen",
            initial_directory=str(self.ctx.cfg.export_dir),
        )
        if not target:
            return
        total = len(books)
        self._set_status(f"Exportiere {total} Bücher nach {target} …")
        try:
            result = await asyncio.to_thread(self.lib.copy_books, books, Path(target))
        except Exception as exc:  # Ordner nicht schreibbar o. Ä.
            log.error("Massen-Export fehlgeschlagen: %s", exc)
            self.refresh()
            self._set_status("Massen-Export fehlgeschlagen")
            self.ctx.snack(f"Export fehlgeschlagen: {exc}")
            return
        if result["ok_ids"]:  # DB bleibt im UI-Thread (SQLite ist thread-gebunden)
            self.lib.repo.mark_exported(result["ok_ids"])
        exported = len(result["exported"])
        failed = result["failed"]
        self.refresh()
        if failed:
            names = ", ".join(title for title, _ in failed[:3])
            suffix = f" (+{len(failed) - 3} weitere)" if len(failed) > 3 else ""
            msg = (
                f"{exported} von {total} exportiert, {len(failed)} fehlgeschlagen: {names}{suffix}"
            )
        else:
            msg = f"{exported} von {total} exportiert nach {target}"
        self._set_status(msg)
        self.ctx.snack(msg)

    def _open_author_rename(self, e=None) -> None:
        """Öffnet den Dialog zum Vereinheitlichen von Autor:innen-Namen."""
        self.reset_modifiers()

        def on_renamed(old: str, new: str, count: int) -> None:
            if self.state["author"] == old:
                self.state["author"] = new
                self.author_dd.value = new
            self.refresh_filters()
            self.refresh()

        open_author_rename_dialog(self.ctx, on_renamed=on_renamed)

    def _collections_changed(self) -> None:
        """Aktualisiert Filter/Raster nach Sammlungsänderungen."""
        self.refresh_filters()
        self.refresh()
        if not is_dialog_open(self.ctx.page):
            self.focus_modifiers()

    def _assign_collections(self, books: list[Book]) -> None:
        """Öffnet den Zuordnungsdialog für Einzelbuch oder Auswahl."""
        if not books:
            return
        self.reset_modifiers()
        open_assign_collections_dialog(self.ctx, books, on_changed=self._collections_changed)

    def _open_collections_dialog(self, e=None) -> None:
        """Öffnet den Verwaltungsdialog für Sammlungen."""
        self.reset_modifiers()
        open_manage_collections_dialog(self.ctx, on_changed=self._collections_changed)

    def _edit_selected(self, e) -> None:
        self._edit_books(self._selected_books())

    def _edit_books(self, books: list[Book]) -> None:
        """Gruppen-Edit: Serie, Tags und Autor:innen für die Bücher setzen."""
        if not books:
            return
        self.reset_modifiers()
        ids = [b.id for b in books]
        # Vorbefüllung nur bei einheitlichem Wert über alle ausgewählten Bücher
        series_values = {b.series for b in books}
        tags_values = {tuple(b.tags) for b in books}
        author_values = {tuple(b.authors) for b in books}
        series_init = next(iter(series_values)) if len(series_values) == 1 else ""
        tags_init = ", ".join(next(iter(tags_values))) if len(tags_values) == 1 else ""
        authors_init = (
            format_authors(list(next(iter(author_values)))) if len(author_values) == 1 else ""
        )

        page = self.ctx.page
        series_f = ft.TextField(label="Serie (leer = unverändert)", value=series_init, dense=True)
        tags_f = ft.TextField(
            label="Tags, kommagetrennt (leer = unverändert)", value=tags_init, dense=True
        )
        authors_f = ft.TextField(
            label="Autor:innen, mit Semikolon getrennt (leer = unverändert)",
            value=authors_init,
            dense=True,
        )
        warning = ft.Text(
            "Achtung: Ersetzt die bisherigen Autor:innen aller ausgewählten Bücher.",
            size=12,
            color=ft.Colors.ERROR,
            visible=False,
        )

        def toggle_warning(e2=None) -> None:
            warning.visible = bool(replace_cb.value)
            _update(warning)

        replace_cb = ft.Checkbox(
            label="Bestehende Autor:innen ersetzen",
            value=False,
            on_change=toggle_warning,
        )

        def commit(series: str, tags: list[str], authors: list[str], replace: bool) -> None:
            changed = self.lib.save_edits_many(
                ids,
                series=series,
                tags=tags,
                authors=authors,
                replace_authors=replace,
            )
            page.pop_dialog()
            self.refresh_filters()
            self.refresh()
            if changed:
                word = "Buch" if changed == 1 else "Bücher"
                self.ctx.snack(f"Metadaten für {changed} {word} aktualisiert")
            else:
                self.ctx.snack("Keine Änderung – leere Felder bleiben unberührt")

        def apply(e2=None) -> None:
            series = series_f.value.strip()
            tags = [t.strip() for t in tags_f.value.split(",") if t.strip()]
            authors = parse_authors(authors_f.value)
            replace = bool(replace_cb.value)
            if replace and authors:
                count = len(books)
                word = "Buch" if count == 1 else "Bücher"

                def do_replace(e3=None) -> None:
                    page.pop_dialog()  # Bestätigung schließen
                    commit(series, tags, authors, True)

                confirm = ft.AlertDialog(
                    modal=True,
                    title=ft.Text("Autor:innen ersetzen?"),
                    content=ft.Column(
                        [
                            ft.Text(
                                f"Die bisherigen Autor:innen von {count} {word} werden "
                                "ersetzt durch:"
                            ),
                            ft.Text(format_authors(authors), weight=ft.FontWeight.BOLD),
                            ft.Text(
                                "Die EPUB-Dateien bleiben unverändert.",
                                size=12,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                        ],
                        spacing=8,
                        tight=True,
                    ),
                    actions=[
                        ft.TextButton("Abbrechen", on_click=lambda e3: page.pop_dialog()),
                        ft.FilledButton(
                            "Ersetzen",
                            icon=ft.Icons.FIND_REPLACE,
                            style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR),
                            on_click=do_replace,
                        ),
                    ],
                    actions_alignment=ft.MainAxisAlignment.END,
                )
                page.show_dialog(confirm)
                return
            commit(series, tags, authors, replace)

        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text(f"Metadaten bearbeiten ({len(books)} ausgewählt)"),
            content=ft.Column(
                [
                    series_f,
                    tags_f,
                    authors_f,
                    replace_cb,
                    warning,
                    ft.Text(
                        "Nur ausgefüllte Felder werden angewendet; Tags ersetzen "
                        "bisherige Tags der Auswahl. Autor:innen werden standardmäßig "
                        "ohne Dubletten hinzugefügt.",
                        size=11,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                ],
                spacing=12,
                tight=True,
                width=460,
            ),
            actions=[
                ft.TextButton("Abbrechen", on_click=lambda e2: page.pop_dialog()),
                ft.FilledButton("Übernehmen", icon=ft.Icons.SAVE, on_click=apply),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.show_dialog(dlg)

    def _delete_selected(self, e) -> None:
        self._delete_books(self._selected_books())

    def _delete_books(self, books: list[Book]) -> None:
        """Löscht die übergebenen Bücher nach einer gemeinsamen Rückfrage."""
        if not books:
            return
        self.reset_modifiers()
        n = len(books)
        page = self.ctx.page
        trash = self.lib.archive_dir / ".trash"

        def do_delete(e2) -> None:
            page.pop_dialog()
            self.lib.delete_many(books)
            deleted_ids = {b.id for b in books}
            self.state["selected"] -= deleted_ids
            for book_id in deleted_ids:
                self._card_cache.pop(book_id, None)
            self.refresh_filters()
            self.refresh()
            word = "Buch" if n == 1 else "Bücher"
            self.ctx.snack(f"{n} {word} gelöscht – wiederherstellbar in {trash}")

        subject = "Das ausgewählte Buch" if n == 1 else f"Die {n} ausgewählten Bücher"
        dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text(f"{n} {'Buch' if n == 1 else 'Bücher'} löschen?"),
            content=ft.Text(
                f"{subject} werden aus der Bibliothek entfernt. Die EPUB-Dateien "
                f"wandern in den Papierkorb ({trash}) und können von dort "
                "wiederhergestellt werden."
            ),
            actions=[
                ft.TextButton("Abbrechen", on_click=lambda e2: page.pop_dialog()),
                ft.FilledButton(
                    "Löschen",
                    icon=ft.Icons.DELETE,
                    on_click=do_delete,
                    style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR),
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.show_dialog(dlg)

    def _set_status(self, text: str) -> None:
        self.status.value = text
        _update(self.status)

    # ---------------------------------------------------------- Refresh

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
        _update(self.collection_dd)
        _update(self.author_dd)
        _update(self.lang_dd)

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
        _update(self.content)
        _update(self.selection_bar)
        self.status.value = (
            f"{len(shown)} von {self.lib.repo.count()} Büchern · "
            f"{self.total_covers} Cover · FTS5-Suche aktiv"
        )
        _update(self.status)
