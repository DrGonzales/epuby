"""Aufbau der Leseansicht: Kopfleiste, Lesefläche und Steuerleiste."""

from __future__ import annotations

import flet as ft

from epuby.ui import pagination
from epuby.ui.views.reader.constants import (
    CLICK_ZONE_WIDTH,
    MAX_WIDTH,
    MIN_WIDTH,
    SCHEMES,
    WIDTH_STEP,
)
from epuby.ui.views.reader.external import open_external
from epuby.ui.views.reader.styles import build_stylesheet


class ReaderLayoutMixin:
    """Erzeugt AppBar, Lesefläche, Navigationszonen und Toolbar."""

    def _build(self) -> None:
        self._build_appbar()
        self._build_reading_area()
        self._build_toolbar()

    def _build_appbar(self) -> None:
        self.back_btn = ft.IconButton(
            ft.Icons.ARROW_BACK, tooltip="Zurück zur Bibliothek", on_click=lambda e: self.close()
        )
        self.external_btn = ft.IconButton(
            ft.Icons.OPEN_IN_NEW,
            tooltip="Extern öffnen",
            on_click=lambda e: open_external(self.book.path),
        )
        self.zen_btn = ft.IconButton(
            ft.Icons.FULLSCREEN,
            tooltip="Zen-Modus (F11)",
            on_click=lambda e: self._toggle_zen(),
        )
        self.shortcuts_btn = ft.IconButton(
            ft.Icons.KEYBOARD,
            tooltip="Tastenkürzel (F1)",
            on_click=self._show_shortcuts,
        )
        self.title_text = ft.Text(
            self.book.title,
            size=17,
            weight=ft.FontWeight.BOLD,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        self.appbar = ft.AppBar(
            leading=self.back_btn,
            title=ft.Row(
                [ft.Icon(ft.Icons.MENU_BOOK), self.title_text],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            actions=[self.zen_btn, self.shortcuts_btn, self.external_btn, ft.Container(width=8)],
        )

    def _build_reading_area(self) -> None:
        self.md = ft.Markdown(
            value="",
            selectable=True,
            extension_set=ft.MarkdownExtensionSet.GITHUB_WEB,
            md_style_sheet=build_stylesheet(self.state["font"], self.palette),
            on_tap_link=self._on_link,
            on_size_change=self._on_content_size,
        )
        # Füllt die letzte, ggf. kürzere Seite bis zur vollen Viewporthöhe auf,
        # damit jede Seite exakt bei page * viewport beginnt (kein Überlappen).
        self.bottom_spacer = ft.Container(height=0)
        self.scroll_col = ft.Column(
            [self.md, self.bottom_spacer],
            scroll=ft.ScrollMode.HIDDEN,
            expand=True,
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            on_scroll=self._on_scroll,
            on_size_change=self._on_viewport_size,
        )
        self.width_container = ft.Container(
            width=self.state["width"],
            padding=ft.Padding.symmetric(horizontal=24, vertical=8),
            content=self.scroll_col,
        )
        self.reading_area = ft.Row(
            [self.width_container],
            expand=True,
            alignment=ft.MainAxisAlignment.CENTER,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        self.prev_zone = ft.GestureDetector(expand=True, on_tap=lambda e: self._turn(-1))
        self.next_zone = ft.GestureDetector(expand=True, on_tap=lambda e: self._turn(1))
        self.prev_zone_box = ft.Container(
            left=0,
            top=0,
            bottom=0,
            width=CLICK_ZONE_WIDTH,
            content=self.prev_zone,
        )
        self.next_zone_box = ft.Container(
            right=0,
            top=0,
            bottom=0,
            width=CLICK_ZONE_WIDTH,
            content=self.next_zone,
        )
        self.zen_exit = ft.IconButton(
            ft.Icons.FULLSCREEN_EXIT,
            tooltip="Zen-Modus beenden (Esc)",
            visible=False,
            on_click=lambda e: self._exit_zen(),
        )
        self.reading_stack = ft.Stack(
            [
                self.reading_area,
                self.prev_zone_box,
                self.next_zone_box,
                ft.Container(content=self.zen_exit, right=16, top=12),
            ],
            expand=True,
            fit=ft.StackFit.EXPAND,
        )

    def _build_toolbar(self) -> None:
        fs = self.state["font"]

        self.chapter_dd = ft.Dropdown(
            width=300,
            dense=True,
            value=str(self.state["idx"]),
            options=[
                ft.dropdown.Option(str(c.index), f"{c.index + 1}. {c.title}") for c in self.chapters
            ],
            on_select=lambda e: self._go(int(e.control.value or 0), save=True),
        )
        self.prev_btn = ft.IconButton(
            ft.Icons.SKIP_PREVIOUS,
            tooltip="Vorheriges Kapitel (Alt+Links)",
            on_click=lambda e: self._go(self.state["idx"] - 1, save=True),
        )
        self.next_btn = ft.IconButton(
            ft.Icons.SKIP_NEXT,
            tooltip="Nächstes Kapitel (Alt+Rechts)",
            on_click=lambda e: self._go(self.state["idx"] + 1, save=True),
        )
        self.page_prev_btn = ft.IconButton(
            ft.Icons.CHEVRON_LEFT,
            tooltip="Vorherige Seite (Bild auf, linke Randzone)",
            on_click=lambda e: self._turn(-1),
        )
        self.page_label = ft.Text(pagination.page_label(0, 1), size=12)
        self.page_next_btn = ft.IconButton(
            ft.Icons.CHEVRON_RIGHT,
            tooltip="Nächste Seite (Bild ab, rechte Randzone)",
            on_click=lambda e: self._turn(1),
        )
        self.font_minus = ft.IconButton(
            ft.Icons.REMOVE,
            tooltip="Schrift kleiner (Strg+Minus)",
            on_click=lambda e: self._change_font(-2),
        )
        self.font_label = ft.Text(f"{fs} px", size=12)
        self.font_plus = ft.IconButton(
            ft.Icons.ADD,
            tooltip="Schrift größer (Strg+Plus)",
            on_click=lambda e: self._change_font(2),
        )
        self.scheme_dd = ft.Dropdown(
            width=120,
            dense=True,
            tooltip="Farbschema (Strg+1 Hell, Strg+2 Sepia, Strg+3 Dunkel)",
            value=self.state["scheme"],
            options=[ft.dropdown.Option(key, label) for key, label in SCHEMES.items()],
            on_select=self._change_scheme,
        )
        self.width_label = ft.Text("Breite", size=12)
        self.width_slider = ft.Slider(
            min=MIN_WIDTH,
            max=MAX_WIDTH,
            divisions=(MAX_WIDTH - MIN_WIDTH) // WIDTH_STEP,
            value=self.state["width"],
            width=110,
            label="{value} px",
            tooltip="Lesebreite (Strg+Links/Rechts)",
            on_change=self._change_width,
            on_change_end=self._save_width,
        )
        self.temp_icon = ft.Icon(ft.Icons.THERMOSTAT, size=18)
        self.temp_slider = ft.Slider(
            min=-1,
            max=1,
            divisions=20,
            value=self.state["temperature"],
            width=120,
            tooltip="Temperatur (Alt+Hoch/Runter)",
            on_change=self._change_temperature,
            on_change_end=self._save_temperature,
        )
        self.divider = ft.Container(width=self.state["width"], height=1)

        self.toolbar = ft.Container(
            content=ft.Row(
                [
                    self.prev_btn,
                    self.chapter_dd,
                    self.next_btn,
                    ft.Container(width=4),
                    self.page_prev_btn,
                    self.page_label,
                    self.page_next_btn,
                    ft.Container(width=12),
                    self.font_minus,
                    self.font_label,
                    self.font_plus,
                    ft.Container(width=8),
                    self.width_label,
                    self.width_slider,
                    ft.Container(width=8),
                    self.scheme_dd,
                    self.temp_icon,
                    self.temp_slider,
                ],
                spacing=4,
                run_spacing=4,
                wrap=True,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding.symmetric(horizontal=24, vertical=8),
        )
        self.control = ft.Container(
            expand=True,
            content=ft.Column(
                [self.toolbar, self.divider, self.reading_stack],
                expand=True,
                spacing=0,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )
