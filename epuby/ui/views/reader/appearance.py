"""Darstellung der Leseansicht: Palette, Schrift, Breite und Temperatur."""

from __future__ import annotations

import flet as ft

from epuby.ui.theme import reader_palette
from epuby.ui.views.reader import common
from epuby.ui.views.reader.constants import DEFAULT_WIDTH, SCHEMES, clamp_width
from epuby.ui.views.reader.styles import build_stylesheet, style_dropdown


class ReaderAppearanceMixin:
    """Wendet Leseschema, Temperatur, Schriftgröße und Lesebreite an."""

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
        self.md.md_style_sheet = build_stylesheet(self.state["font"], p)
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
        style_dropdown(self.chapter_dd, p)
        style_dropdown(self.scheme_dd, p)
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
            common._update(control)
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
        self.md.md_style_sheet = build_stylesheet(self.state["font"], self.palette)
        self.ctx.lib.repo.set_setting("reader.font_size", str(self.state["font"]))
        self._refresh()

    def _apply_width(self) -> None:
        self.width_container.width = self.state["width"]
        self.divider.width = self.state["width"]
        self.width_slider.value = self.state["width"]
        for control in (self.width_container, self.divider, self.width_slider):
            common._update(control)

    def _change_width(self, e) -> None:
        self.state["width"] = clamp_width(e.control.value or DEFAULT_WIDTH)
        self._invalidate_other_measurements()
        self._apply_width()

    def _save_width(self, e) -> None:
        self.ctx.lib.repo.set_setting("reader.line_width", str(self.state["width"]))

    def _change_width_by(self, delta: int) -> None:
        self.state["width"] = clamp_width(self.state["width"] + delta)
        self._invalidate_other_measurements()
        self._apply_width()
        self.ctx.lib.repo.set_setting("reader.line_width", str(self.state["width"]))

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
