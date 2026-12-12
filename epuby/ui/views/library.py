"""Bibliotheks-Ansicht: Toolbar (Suche/Filter/Sortierung), Cover-Raster, Liste, Statuszeile."""

from __future__ import annotations

import asyncio
from collections.abc import Callable

import flet as ft

from epuby.core.library import Book
from epuby.ui.components.books import book_card, book_row
from epuby.ui.context import AppContext


class LibraryView:
    """Raster-/Listenansicht der Sammlung mit Suche und Filtern."""

    def __init__(
        self,
        ctx: AppContext,
        on_open_detail: Callable[[Book], None],
        on_open_reader: Callable[[Book], None],
    ) -> None:
        self.ctx = ctx
        self.lib = ctx.lib
        self.on_open_detail = on_open_detail
        self.on_open_reader = on_open_reader
        self.state = {
            "query": "",
            "author": "",
            "language": "",
            "sort": "title",
            "grid": True,
            "seq": 0,
        }
        self.total_covers = self.lib.repo.covers_count()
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
        )
        self.author_dd = self._dropdown("Autor", self.lib.repo.authors(), "author")
        self.lang_dd = self._dropdown("Sprache", self.lib.repo.languages(), "language", width=140)
        self.sort_dd = ft.Dropdown(
            label="Sortierung",
            width=170,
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
        self.view_btn = ft.IconButton(
            ft.Icons.VIEW_LIST, tooltip="Listenansicht", on_click=lambda e: self.toggle_view()
        )
        self.toolbar = ft.Container(
            padding=ft.Padding(left=16, right=16, top=12, bottom=4),
            content=ft.Row([self.search, self.author_dd, self.lang_dd, self.sort_dd], spacing=10),
        )
        self.grid = ft.GridView(
            expand=True,
            max_extent=220,
            child_aspect_ratio=0.52,
            spacing=18,
            run_spacing=18,
            padding=16,
            build_controls_on_demand=True,
        )
        self.list_view = ft.ListView(expand=True, spacing=4, padding=16, visible=False)
        self.content = ft.Container(expand=True, content=ft.Stack([self.grid, self.list_view]))
        self.status = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.footer = ft.Container(
            padding=ft.Padding(left=16, right=16, top=4, bottom=10),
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

    def _dropdown(self, label: str, values: list[str], key: str, width: int = 190) -> ft.Dropdown:
        return ft.Dropdown(
            label=label,
            width=width,
            dense=True,
            border=ft.OutlineInputBorder(border_radius=12),
            value="",
            options=[ft.dropdown.Option("", "Alle")] + [ft.dropdown.Option(v, v) for v in values],
            on_select=lambda e: self._set_filter(key, e.control.value),
        )

    # ---------------------------------------------------------- Aktionen

    async def _on_search(self, e) -> None:
        # Debounce: erst 250 ms nach dem letzten Tastendruck suchen
        self.state["seq"] += 1
        seq = self.state["seq"]
        self.state["query"] = e.control.value
        await asyncio.sleep(0.25)
        if seq == self.state["seq"]:
            self.refresh()

    def _set_filter(self, key: str, value: str) -> None:
        self.state[key] = value
        self.refresh()

    def toggle_view(self) -> None:
        self.state["grid"] = not self.state["grid"]
        self.view_btn.icon = ft.Icons.VIEW_LIST if self.state["grid"] else ft.Icons.GRID_VIEW
        self.view_btn.tooltip = "Listenansicht" if self.state["grid"] else "Rasteransicht"
        self.refresh()

    def refresh_filters(self) -> None:
        self.author_dd.options = [ft.dropdown.Option("", "Alle")] + [
            ft.dropdown.Option(v, v) for v in self.lib.repo.authors()
        ]
        self.lang_dd.options = [ft.dropdown.Option("", "Alle")] + [
            ft.dropdown.Option(v, v) for v in self.lib.repo.languages()
        ]
        self.author_dd.update()
        self.lang_dd.update()

    def refresh(self) -> None:
        shown = self.lib.books(
            self.state["query"], self.state["author"], self.state["language"], self.state["sort"]
        )
        self.grid.visible = self.state["grid"]
        self.list_view.visible = not self.state["grid"]
        # Nur die aktive Ansicht neu bauen; gezielte Updates statt page.update()
        if self.state["grid"]:
            self.grid.controls = [book_card(b, self.on_open_detail) for b in shown]
        else:
            self.list_view.controls = [
                book_row(b, self.on_open_detail, self.on_open_reader, self.ctx.export_book)
                for b in shown
            ]
        self.grid.update()
        self.list_view.update()
        self.status.value = (
            f"{len(shown)} von {self.lib.repo.count()} Büchern · "
            f"{self.total_covers} Cover · FTS5-Suche aktiv"
        )
        self.status.update()
