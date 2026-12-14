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
from epuby.ui.context import AppContext
from epuby.ui.theme import reader_palette

log = logging.getLogger(__name__)

SERIF = "Georgia"
SERIF_FALLBACK = ["Noto Serif", "DejaVu Serif", "Liberation Serif"]
SCHEMES = {"hell": "Hell", "sepia": "Sepia", "dunkel": "Dunkel"}
DEFAULT_WIDTH = 720
MIN_WIDTH = 480
MAX_WIDTH = 900
WIDTH_STEP = 20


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
        restore = 0.0
        if position and 0 <= int(position["chapter"]) < len(self.chapters):
            start = int(position["chapter"])
            restore = max(0.0, float(position["scroll_offset"]))
        self.state = {
            "idx": start,
            "font": settings["font"],
            "width": settings["width"],
            "scheme": settings["scheme"],
            "temperature": settings["temperature"],
            "scroll": restore,
            "zen": False,
            "closed": False,
        }
        self._fullscreen_before = False
        self.palette = reader_palette(self.state["scheme"], self.state["temperature"])
        self._build()
        self._apply_palette()
        self._go(start, restore=restore, initial=True)
        self._prev_keyboard = getattr(self.page, "on_keyboard_event", None)
        self.page.on_keyboard_event = self._on_keyboard

    # ---------------------------------------------------------- Einstellungen

    def _load_settings(self) -> dict:
        repo = self.ctx.lib.repo
        scheme = repo.get_setting("reader.scheme", "hell")
        if scheme not in SCHEMES:
            scheme = "hell"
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
            tooltip="Zen-Modus (Vollbild)",
            on_click=lambda e: self._enter_zen(),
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
            actions=[self.zen_btn, self.external_btn, ft.Container(width=8)],
        )

        self.md = ft.Markdown(
            value="",
            selectable=True,
            extension_set=ft.MarkdownExtensionSet.GITHUB_WEB,
            md_style_sheet=self._stylesheet(fs),
            on_tap_link=self._on_link,
        )
        self.scroll_col = ft.Column(
            [self.md],
            scroll=ft.ScrollMode.AUTO,
            expand=True,
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            on_scroll=self._on_scroll,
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
        self.zen_exit = ft.IconButton(
            ft.Icons.FULLSCREEN_EXIT,
            tooltip="Zen-Modus beenden (Esc)",
            visible=False,
            on_click=lambda e: self._exit_zen(),
        )
        self.reading_stack = ft.Stack(
            [
                self.reading_area,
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
            tooltip="Vorheriges Kapitel",
            on_click=lambda e: self._go(self.state["idx"] - 1, save=True),
        )
        self.next_btn = ft.IconButton(
            ft.Icons.SKIP_NEXT,
            tooltip="Nächstes Kapitel",
            on_click=lambda e: self._go(self.state["idx"] + 1, save=True),
        )
        self.font_minus = ft.IconButton(
            ft.Icons.REMOVE,
            tooltip="Schrift kleiner",
            on_click=lambda e: self._change_font(-2),
        )
        self.font_label = ft.Text(f"{fs} px", size=12)
        self.font_plus = ft.IconButton(
            ft.Icons.ADD,
            tooltip="Schrift größer",
            on_click=lambda e: self._change_font(2),
        )
        self.scheme_dd = ft.Dropdown(
            width=120,
            dense=True,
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
            self.prev_btn,
            self.next_btn,
            self.font_minus,
            self.font_plus,
        ):
            control.icon_color = p.text
        for text in (self.font_label, self.width_label):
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
            self.back_btn,
            self.external_btn,
            self.zen_btn,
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

    def _change_font(self, delta: int) -> None:
        self.state["font"] = max(12, min(28, self.state["font"] + delta))
        self.font_label.value = f"{self.state['font']} px"
        self.md.md_style_sheet = self._stylesheet(self.state["font"])
        self.ctx.lib.repo.set_setting("reader.font_size", str(self.state["font"]))
        self._refresh()

    def _change_width(self, e) -> None:
        self.state["width"] = _clamp_width(e.control.value or DEFAULT_WIDTH)
        self.width_container.width = self.state["width"]
        self.divider.width = self.state["width"]
        _update(self.width_container)
        _update(self.divider)

    def _save_width(self, e) -> None:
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

    def _on_keyboard(self, e) -> None:
        key = str(getattr(e, "key", "")).replace(" ", "").casefold()
        if key in {"escape", "esc"} and self.state["zen"]:
            self._exit_zen()

    def _change_scheme(self, e) -> None:
        value = e.control.value or "hell"
        self.state["scheme"] = value if value in SCHEMES else "hell"
        self.ctx.lib.repo.set_setting("reader.scheme", self.state["scheme"])
        self._apply_palette()

    def _change_temperature(self, e) -> None:
        self.state["temperature"] = max(-1.0, min(1.0, float(e.control.value or 0.0)))
        self._apply_palette()

    def _save_temperature(self, e) -> None:
        self.ctx.lib.repo.set_setting("reader.temperature", f"{self.state['temperature']:.2f}")

    # ------------------------------------------------------------------ Lesen

    def _on_scroll(self, e) -> None:
        self.state["scroll"] = max(0.0, float(e.pixels))
        if e.event_type == ft.ScrollType.END:
            self._save_position()

    def _on_link(self, e) -> None:
        href = getattr(e, "data", "") or ""
        if href.startswith(("http://", "https://")):
            return
        idx = self.reader.find_chapter(href, relative_to=self.chapters[self.state["idx"]].href)
        if idx is not None:
            self._go(idx, save=True)

    def _go(
        self, idx: int, restore: float = 0.0, save: bool = False, initial: bool = False
    ) -> None:
        if not self.chapters:
            return
        idx = max(0, min(len(self.chapters) - 1, idx))
        self.state["idx"] = idx
        self.state["scroll"] = max(0.0, restore)
        self.md.value = self.reader.chapter_markdown(idx)
        self.chapter_dd.value = str(idx)
        self.prev_btn.disabled = idx == 0
        self.next_btn.disabled = idx == len(self.chapters) - 1
        for control in (self.md, self.chapter_dd, self.prev_btn, self.next_btn):
            _update(control)
        if save:
            self._save_position()
        if initial and self.state["scroll"] <= 0:
            return
        self._scroll_to(self.state["scroll"])

    def _scroll_to(self, offset: float) -> None:
        if not hasattr(self.page, "run_task"):
            return

        async def scroller() -> None:
            await asyncio.sleep(0.05)
            await self.scroll_col.scroll_to(offset=max(0.0, offset), duration=0)

        self.page.run_task(scroller)

    def _save_position(self) -> None:
        self.ctx.lib.repo.save_reading_position(
            self.book.id, self.state["idx"], max(0.0, float(self.state["scroll"]))
        )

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
