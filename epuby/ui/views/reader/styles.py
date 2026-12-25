"""Lesetypografie und Control-Styles der Leseansicht."""

from __future__ import annotations

import flet as ft

from epuby.ui.theme import ReaderPalette
from epuby.ui.views.reader.constants import SERIF, SERIF_FALLBACK


def build_stylesheet(font_size: int, palette: ReaderPalette) -> ft.MarkdownStyleSheet:
    """Markdown-Stile aus Schriftgröße und aktueller Lesepalette."""

    def style(size: int, color: str | None = None, **kwargs) -> ft.TextStyle:
        return ft.TextStyle(
            size=size,
            height=kwargs.pop("height", 1.7),
            color=color or palette.text,
            font_family=SERIF,
            font_family_fallback=SERIF_FALLBACK,
            **kwargs,
        )

    return ft.MarkdownStyleSheet(
        p_text_style=style(font_size),
        h1_text_style=style(font_size + 8, height=1.35, weight=ft.FontWeight.BOLD),
        h2_text_style=style(font_size + 4, height=1.4, weight=ft.FontWeight.BOLD),
        h3_text_style=style(font_size + 2, height=1.45, weight=ft.FontWeight.W_600),
        blockquote_text_style=style(font_size, height=1.6, italic=True, color=palette.muted),
        a_text_style=style(font_size, color=palette.accent),
        code_text_style=style(font_size - 1, height=1.4),
        list_bullet_text_style=style(font_size),
        table_body_text_style=style(font_size - 1, height=1.4),
        table_head_text_style=style(font_size - 1, height=1.4, weight=ft.FontWeight.BOLD),
    )


def style_dropdown(dropdown: ft.Dropdown, palette: ReaderPalette) -> None:
    """Färbt ein Dropdown passend zur Lesepalette."""
    dropdown.text_style = ft.TextStyle(color=palette.text, size=13)
    dropdown.label_style = ft.TextStyle(color=palette.muted, size=12)
    dropdown.border_color = palette.divider
    dropdown.focused_border_color = palette.accent
