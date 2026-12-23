"""Leseansicht: Kopfleiste, Kapitel-Navigation, Lesedesign und Leseposition."""

from __future__ import annotations

import asyncio
import logging
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import flet as ft

from epuby.core.library import Book
from epuby.core.reader import EpubReader
from epuby.ui import pagination
from epuby.ui.components.shortcuts import build_shortcuts_dialog
from epuby.ui.context import AppContext
from epuby.ui.shortcuts import handle_dialog_escape, is_dialog_open, matches
from epuby.ui.theme import reader_palette

log = logging.getLogger(__name__)

SERIF = "Georgia"
SERIF_FALLBACK = ["Noto Serif", "DejaVu Serif", "Liberation Serif"]
SCHEMES = {"hell": "Hell", "sepia": "Sepia", "dunkel": "Dunkel"}
DEFAULT_WIDTH = 720
MIN_WIDTH = 480
MAX_WIDTH = 900
WIDTH_STEP = 20
DEFAULT_VIEWPORT = 600.0
CLICK_ZONE_WIDTH = 56
PAGE_SCROLL_DURATION = 180


def _clamp_width(value: float | int) -> int:
    """Begrenzt die Lesebreite auf den erlaubten Bereich und rundet auf Schritte."""
    width = int(round(float(value) / WIDTH_STEP) * WIDTH_STEP)
    return max(MIN_WIDTH, min(MAX_WIDTH, width))


def _open_external(path: Path) -> None:
    """Öffnet das EPUB im externen Standard-Reader (volles Original-Layout)."""
    if sys.platform == "win32":
        os.startfile(str(path))  # noqa: S606
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def _update(control: ft.Control) -> None:
    """Update nur, wenn der Control am Page-Baum hängt (headless-tolerant)."""
    if getattr(control, "parent", None) is not None:
        control.update()


class ReaderView:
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
            "width": _clamp_width(width),
        }

    def _style_dropdown(self, dropdown: ft.Dropdown) -> None:
        dropdown.text_style = ft.TextStyle(color=self.palette.text, size=13)
        dropdown.label_style = ft.TextStyle(color=self.palette.muted, size=12)
        dropdown.border_color = self.palette.divider
        dropdown.focused_border_color = self.palette.accent

    # ------------------------------------------------------------------ Aufbau

    def _build(self) -> None:
        fs = self.state["font"]

        self.back_btn = ft.IconButton(
            ft.Icons.ARROW_BACK, tooltip="Zurück zur Bibliothek", on_click=lambda e: self.close()
        )
        self.external_btn = ft.IconButton(
            ft.Icons.OPEN_IN_NEW,
            tooltip="Extern öffnen",
            on_click=lambda e: _open_external(self.book.path),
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

        self.md = ft.Markdown(
            value="",
            selectable=True,
            extension_set=ft.MarkdownExtensionSet.GITHUB_WEB,
            md_style_sheet=self._stylesheet(fs),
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

    def _stylesheet(self, font_size: int) -> ft.MarkdownStyleSheet:
        p = self.palette

        def style(size: int, color: str | None = None, **kwargs) -> ft.TextStyle:
            return ft.TextStyle(
                size=size,
                height=kwargs.pop("height", 1.7),
                color=color or p.text,
                font_family=SERIF,
                font_family_fallback=SERIF_FALLBACK,
                **kwargs,
            )

        return ft.MarkdownStyleSheet(
            p_text_style=style(font_size),
            h1_text_style=style(font_size + 8, height=1.35, weight=ft.FontWeight.BOLD),
            h2_text_style=style(font_size + 4, height=1.4, weight=ft.FontWeight.BOLD),
            h3_text_style=style(font_size + 2, height=1.45, weight=ft.FontWeight.W_600),
            blockquote_text_style=style(font_size, height=1.6, italic=True, color=p.muted),
            a_text_style=style(font_size, color=p.accent),
            code_text_style=style(font_size - 1, height=1.4),
            list_bullet_text_style=style(font_size),
            table_body_text_style=style(font_size - 1, height=1.4),
            table_head_text_style=style(font_size - 1, height=1.4, weight=ft.FontWeight.BOLD),
        )

    # -------------------------------------------------------------- Darstellung

    def _apply_palette(self) -> None:
        self.palette = reader_palette(self.state["scheme"], self.state["temperature"])
        p = self.palette
        self.control.bgcolor = p.background
        self.toolbar.bgcolor = p.background
        self.divider.bgcolor = p.divider
        self.title_text.color = p.text
        self.appbar.bgcolor = p.background
        self.appbar.color = p.text
        self.appbar.title_text_style = ft.TextStyle(color=p.text, size=17)
        self.md.md_style_sheet = self._stylesheet(self.state["font"])
        for control in (
            self.back_btn,
            self.external_btn,
            self.zen_btn,
            self.shortcuts_btn,
            self.prev_btn,
            self.next_btn,
            self.page_prev_btn,
            self.page_next_btn,
            self.font_minus,
            self.font_plus,
        ):
            control.icon_color = p.text
        for text in (self.font_label, self.width_label, self.page_label):
            text.color = p.muted
        self.zen_exit.icon_color = p.text
        self.zen_exit.bgcolor = ft.Colors.with_opacity(0.12, p.text)
        self.temp_icon.color = p.muted
        for slider in (self.width_slider, self.temp_slider):
            slider.active_color = p.accent
            slider.inactive_color = p.divider
            slider.thumb_color = p.accent
        self._style_dropdown(self.chapter_dd)
        self._style_dropdown(self.scheme_dd)
        self._refresh()

    def _refresh(self) -> None:
        for control in (
            self.control,
            self.toolbar,
            self.divider,
            self.md,
            self.chapter_dd,
            self.scheme_dd,
            self.font_label,
            self.font_minus,
            self.font_plus,
            self.prev_btn,
            self.next_btn,
            self.page_prev_btn,
            self.page_next_btn,
            self.page_label,
            self.back_btn,
            self.external_btn,
            self.zen_btn,
            self.shortcuts_btn,
            self.zen_exit,
            self.temp_icon,
            self.font_label,
            self.width_label,
            self.temp_slider,
            self.width_slider,
            self.width_container,
        ):
            _update(control)
        if hasattr(self.page, "update"):
            try:
                self.page.update()
            except Exception:  # pragma: no cover - headless Stub-Pages
                pass

    def _invalidate_other_measurements(self) -> None:
        """Andere Kapitel müssen nach Umbruchänderungen neu vermessen werden."""
        idx = self.state["idx"]
        self.measured = [False if i != idx else self.measured[i] for i in range(len(self.measured))]

    def _change_font(self, delta: int) -> None:
        self.state["font"] = max(12, min(28, self.state["font"] + delta))
        self.font_label.value = f"{self.state['font']} px"
        self._invalidate_other_measurements()
        self.md.md_style_sheet = self._stylesheet(self.state["font"])
        self.ctx.lib.repo.set_setting("reader.font_size", str(self.state["font"]))
        self._refresh()

    def _apply_width(self) -> None:
        self.width_container.width = self.state["width"]
        self.divider.width = self.state["width"]
        self.width_slider.value = self.state["width"]
        for control in (self.width_container, self.divider, self.width_slider):
            _update(control)

    def _change_width(self, e) -> None:
        self.state["width"] = _clamp_width(e.control.value or DEFAULT_WIDTH)
        self._invalidate_other_measurements()
        self._apply_width()

    def _save_width(self, e) -> None:
        self.ctx.lib.repo.set_setting("reader.line_width", str(self.state["width"]))

    def _change_width_by(self, delta: int) -> None:
        self.state["width"] = _clamp_width(self.state["width"] + delta)
        self._invalidate_other_measurements()
        self._apply_width()
        self.ctx.lib.repo.set_setting("reader.line_width", str(self.state["width"]))

    # -------------------------------------------------------------- Zen-Modus

    def _enter_zen(self) -> None:
        """Blendet die Leisten aus und wechselt nach Möglichkeit ins Vollbild."""
        if self.state["zen"] or self.state["closed"]:
            return
        self.state["zen"] = True
        window = getattr(self.page, "window", None)
        if window is not None:
            self._fullscreen_before = bool(getattr(window, "full_screen", False))
            window.full_screen = True
        self.page.appbar = None
        self.toolbar.visible = False
        self.divider.visible = False
        self.zen_exit.visible = True
        self.ctx.snack("Zen-Modus: Esc oder die Schaltfläche oben rechts beendet ihn.")
        self._refresh()

    def _exit_zen(self) -> None:
        """Stellt Leisten und den vorherigen Vollbildzustand wieder her."""
        if not self.state["zen"]:
            return
        self.state["zen"] = False
        window = getattr(self.page, "window", None)
        if window is not None:
            window.full_screen = self._fullscreen_before
        self.page.appbar = self.appbar
        self.toolbar.visible = True
        self.divider.visible = True
        self.zen_exit.visible = False
        self._refresh()

    def _toggle_zen(self) -> None:
        if self.state["zen"]:
            self._exit_zen()
        else:
            self._enter_zen()

    def _show_shortcuts(self, e=None) -> None:
        """Öffnet den Tastenkürzel-Dialog (AppBar-Button oder F1)."""
        if self.state["closed"] or is_dialog_open(self.page):
            return
        self.page.show_dialog(build_shortcuts_dialog(self.page))

    def _on_keyboard(self, e) -> None:
        if handle_dialog_escape(self.page, e):
            return
        if is_dialog_open(self.page):
            return
        if matches(e, "F1"):
            self._show_shortcuts()
        elif matches(e, "F11"):
            self._toggle_zen()
        elif matches(e, "Esc"):
            if self.state["zen"]:
                self._exit_zen()
        elif matches(e, "Alt+Links"):
            self._go(self.state["idx"] - 1, save=True)
        elif matches(e, "Alt+Rechts"):
            self._go(self.state["idx"] + 1, save=True)
        elif matches(e, "Bild auf") or matches(e, "Pfeil hoch"):
            self._turn(-1)
        elif matches(e, "Bild ab") or matches(e, "Leertaste") or matches(e, "Pfeil runter"):
            self._turn(1)
        elif matches(e, "Strg+Plus"):
            self._change_font(2)
        elif matches(e, "Strg+Minus"):
            self._change_font(-2)
        elif matches(e, "Strg+Links"):
            self._change_width_by(-WIDTH_STEP)
        elif matches(e, "Strg+Rechts"):
            self._change_width_by(WIDTH_STEP)
        elif matches(e, "Strg+1"):
            self._set_scheme("hell")
        elif matches(e, "Strg+2"):
            self._set_scheme("sepia")
        elif matches(e, "Strg+3"):
            self._set_scheme("dunkel")
        elif matches(e, "Alt+Hoch"):
            self._nudge_temperature(0.1)
        elif matches(e, "Alt+Runter"):
            self._nudge_temperature(-0.1)

    def _set_scheme(self, value: str) -> None:
        self.state["scheme"] = value if value in SCHEMES else "hell"
        self.scheme_dd.value = self.state["scheme"]
        self.ctx.lib.repo.set_setting("reader.scheme", self.state["scheme"])
        self._apply_palette()

    def _change_scheme(self, e) -> None:
        self._set_scheme(e.control.value or "hell")

    def _set_temperature(self, value: float, save: bool = False) -> None:
        self.state["temperature"] = round(max(-1.0, min(1.0, float(value))), 2)
        self.temp_slider.value = self.state["temperature"]
        self._apply_palette()
        if save:
            self.ctx.lib.repo.set_setting("reader.temperature", f"{self.state['temperature']:.2f}")

    def _change_temperature(self, e) -> None:
        self._set_temperature(float(e.control.value or 0.0))

    def _save_temperature(self, e) -> None:
        self.ctx.lib.repo.set_setting("reader.temperature", f"{self.state['temperature']:.2f}")

    def _nudge_temperature(self, delta: float) -> None:
        self._set_temperature(self.state["temperature"] + delta, save=True)

    # ------------------------------------------------------------------ Lesen

    def _on_content_size(self, e) -> None:
        """Übernimmt die tatsächlich gerenderte Inhaltshöhe des Kapitels."""
        height = float(getattr(e, "height", 0) or 0)
        if height <= 0:
            return
        changed = abs(height - self.content_height) > 0.5
        if not changed and not self._loading_chapter:
            return
        self.content_height = height
        self._loading_chapter = False
        self._load_token += 1
        self._apply_layout()

    def _on_viewport_size(self, e) -> None:
        """Übernimmt die sichtbare Höhe der Scrollfläche (inkl. Fenster-Resize)."""
        height = float(getattr(e, "height", 0) or 0)
        if height <= 0 or abs(height - self.viewport) <= 0.5:
            return
        self.viewport = height
        self._invalidate_other_measurements()
        if not self._loading_chapter and self.content_height > 0:
            self._apply_layout()

    def _apply_layout(self) -> None:
        """Berechnet Seitenzahl, Auffüll-Spacer und Seitenposition neu."""
        if self.content_height <= 0:
            return
        pages = pagination.page_count(self.content_height, self.viewport)
        total = pages * self.viewport
        spacer = max(0.0, total - self.content_height)
        old_spacer = float(self.bottom_spacer.height or 0)
        spacer_changed = abs(spacer - old_spacer) > 0.5
        if spacer_changed:
            self.bottom_spacer.height = spacer
            _update(self.bottom_spacer)
        self.extent = total
        idx = self.state["idx"]
        self.page_counts[idx] = pages
        self.measured[idx] = True
        self.state["pages"] = pages
        pending_last = self._pending_last_page
        if pending_last:
            self._pending_last_page = False
            self.state["page"] = max(0, pages - 1)
        else:
            self.state["page"] = pagination.clamp_page(self.state["page"], pages)
        self._sync_page_controls()
        self._scroll_to_page(
            self.state["page"],
            delay=0.05 if spacer_changed else 0.0,
        )
        if pending_last:
            self._save_position()

    def _on_scroll(self, e) -> None:
        """Schnappt nach Benutzer-Scrollen auf die nächste Seitenkante."""
        if self.state["closed"] or self._loading_chapter or self._syncing:
            return
        if getattr(e, "event_type", None) != ft.ScrollType.END:
            return
        if not self.measured[self.state["idx"]]:
            return
        pixels = max(0.0, float(getattr(e, "pixels", 0) or 0))
        extent = self.extent if self.extent > 0 else None
        expected = pagination.page_offset(self.state["page"], self.viewport, extent)
        if abs(pixels - expected) <= 2.0:
            return
        page = pagination.clamp_page(
            pagination.page_from_offset(pixels, self.viewport, extent),
            self.state["pages"],
        )
        if page == self.state["page"]:
            self._scroll_to_page(page)
            return
        self.state["page"] = page
        self._sync_page_controls()
        self._scroll_to_page(page)
        self._save_position()

    def _sync_page_controls(self) -> None:
        counts = self.page_counts
        self.page_label.value = pagination.page_label(self.state["page"], self.state["pages"])
        self.page_prev_btn.disabled = (
            pagination.prev_position(self.state["idx"], self.state["page"], counts) is None
        )
        self.page_next_btn.disabled = (
            pagination.next_position(self.state["idx"], self.state["page"], counts) is None
        )
        for control in (self.page_label, self.page_prev_btn, self.page_next_btn):
            _update(control)

    def _turn(self, delta: int) -> None:
        """Blättert eine Seite, auch über Kapitelgrenzen (an Buchgrenzen kein Op)."""
        if self.state["closed"] or not self.chapters or self._loading_chapter:
            return
        idx = self.state["idx"]
        if delta < 0 and self.state["page"] == 0 and idx > 0 and not self.measured[idx - 1]:
            # Vorheriges Kapitel wurde noch nicht gemessen: dort auf der letzten
            # Seite landen, sobald seine tatsächliche Seitenzahl feststeht.
            self._go(idx - 1, page=0, save=True, to_last=True)
            return
        position = (pagination.next_position if delta > 0 else pagination.prev_position)(
            idx, self.state["page"], self.page_counts
        )
        if position is None:
            return
        self._go(position[0], page=position[1], save=True)

    def _on_link(self, e) -> None:
        href = getattr(e, "data", "") or ""
        if href.startswith(("http://", "https://")):
            return
        idx = self.reader.find_chapter(href, relative_to=self.chapters[self.state["idx"]].href)
        if idx is not None:
            self._go(idx, save=True)

    def _go(
        self,
        idx: int,
        page: int = 0,
        save: bool = False,
        initial: bool = False,
        duration: int = PAGE_SCROLL_DURATION,
        to_last: bool = False,
    ) -> None:
        if not self.chapters:
            return
        idx = max(0, min(len(self.chapters) - 1, idx))
        content_changed = idx != self.state["idx"] or initial
        if content_changed:
            self.extent = 0.0
            self.measured[idx] = False
            self._pending_last_page = bool(to_last)
            self._loading_chapter = True
            self.bottom_spacer.height = 0
        self.state["idx"] = idx
        self.state["pages"] = max(1, self.page_counts[idx])
        self.state["page"] = max(0, int(page))
        controls = []
        if content_changed:
            self.md.value = self.reader.chapter_markdown(idx)
            controls.extend((self.md, self.bottom_spacer))
        self.chapter_dd.value = str(idx)
        self.prev_btn.disabled = idx == 0
        self.next_btn.disabled = idx == len(self.chapters) - 1
        controls.extend((self.chapter_dd, self.prev_btn, self.next_btn))
        self._sync_page_controls()
        for control in controls:
            _update(control)
        if save and not self._pending_last_page:
            self._save_position()
        if content_changed:
            # Alten Scroll-Offset sofort zurücksetzen, bevor der neue Inhalt
            # sichtbar wird (sonst klemmt Flutter ihn an die neue Inhaltshöhe).
            self._scroll_to_offset(0, duration=0)
            self._schedule_layout_fallback(idx)
        elif self.measured[idx]:
            self._scroll_to_page(self.state["page"], duration=duration)

    def _schedule_layout_fallback(self, idx: int) -> None:
        """Falls ein Kapitel exakt so hoch ist wie das vorige, kommt kein
        Größenereignis; dann nach kurzer Frist mit der bekannten Höhe rechnen."""
        self._load_token += 1
        token = self._load_token
        if not hasattr(self.page, "run_task"):
            return

        async def fallback() -> None:
            await asyncio.sleep(0.15)
            if token != self._load_token or self.state["closed"]:
                return
            if self.state["idx"] != idx or not self._loading_chapter:
                return
            if self.content_height <= 0:
                # Noch nie vermessen: auf das Größenereignis warten.
                return
            self._loading_chapter = False
            self._apply_layout()

        self.page.run_task(fallback)

    def _scroll_to_page(self, page: int, duration: int = 0, delay: float = 0.0) -> None:
        extent = self.extent if self.extent > 0 else None
        offset = pagination.page_offset(page, self.viewport, extent)
        self._scroll_to_offset(offset, duration=duration, delay=delay)

    def _scroll_to_offset(self, offset: float, duration: int = 0, delay: float = 0.0) -> None:
        if not hasattr(self.page, "run_task"):
            return
        self._scroll_generation += 1
        generation = self._scroll_generation
        self._syncing = True

        async def scroller() -> None:
            if generation != self._scroll_generation or self.state["closed"]:
                return
            try:
                if delay > 0:
                    await asyncio.sleep(delay)
                if generation != self._scroll_generation or self.state["closed"]:
                    return
                await self.scroll_col.scroll_to(offset=offset, duration=duration)
                await asyncio.sleep(duration / 1000.0 + 0.1)
            except Exception:
                log.debug("Scrollen im Reader fehlgeschlagen", exc_info=True)
            finally:
                if generation == self._scroll_generation:
                    self._syncing = False

        self.page.run_task(scroller)

    def _save_position(self) -> None:
        self.ctx.lib.repo.save_reading_position(self.book.id, self.state["idx"], self.state["page"])

    def close(self) -> None:
        """Speichert die Position und gibt die Bibliothek zurück."""
        if self.state["closed"]:
            return
        self.state["closed"] = True
        if self.state["zen"]:
            self._exit_zen()
        self.page.on_keyboard_event = self._prev_keyboard
        self._save_position()
        self.on_close()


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
