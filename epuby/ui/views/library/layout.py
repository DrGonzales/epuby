"""Aufbau der Bibliotheksansicht: Toolbar, Auswahl-Leiste, Raster, Status."""

from __future__ import annotations

import flet as ft


class LibraryLayoutMixin:
    """Erzeugt die Controls der Bibliotheksansicht."""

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
