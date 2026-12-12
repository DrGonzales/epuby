"""Lese-Dialog: Kapitel-Navigation, Schriftgröße, Markdown-Rendering, externer Fallback."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import flet as ft

from epuby.core.library import Book
from epuby.core.reader import EpubReader
from epuby.ui.context import AppContext
from epuby.ui.theme import SEED


def _open_external(path: Path) -> None:
    """Öffnet das EPUB im externen Standard-Reader (volles Original-Layout)."""
    if sys.platform == "win32":
        os.startfile(str(path))  # noqa: S606
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def open_reader(ctx: AppContext, b: Book) -> None:
    page = ctx.page
    reader = EpubReader(b.path, ctx.lib.data_dir)
    if not reader.chapters:
        ctx.snack("Keine lesbaren Kapitel im EPUB gefunden.")
        return
    rstate = {"idx": 0, "font": 16}

    def stylesheet() -> ft.MarkdownStyleSheet:
        fs = rstate["font"]
        return ft.MarkdownStyleSheet(
            p_text_style=ft.TextStyle(size=fs, height=1.6),
            h1_text_style=ft.TextStyle(size=fs + 8, weight=ft.FontWeight.BOLD),
            h2_text_style=ft.TextStyle(size=fs + 4, weight=ft.FontWeight.BOLD),
            h3_text_style=ft.TextStyle(size=fs + 2, weight=ft.FontWeight.W_600),
            blockquote_text_style=ft.TextStyle(size=fs, italic=True),
        )

    def on_link(e) -> None:
        href = getattr(e, "data", "") or ""
        if href.startswith(("http://", "https://")):
            return
        idx = reader.find_chapter(href, relative_to=reader.chapters[rstate["idx"]].href)
        if idx is not None:
            go(idx)

    md = ft.Markdown(
        value="",
        selectable=True,
        extension_set=ft.MarkdownExtensionSet.GITHUB_WEB,
        md_style_sheet=stylesheet(),
        on_tap_link=on_link,
    )
    scroll_col = ft.Column([md], scroll=ft.ScrollMode.AUTO, expand=True, spacing=0)

    chapter_dd = ft.Dropdown(
        width=340,
        dense=True,
        value="0",
        border=ft.OutlineInputBorder(border_radius=10),
        options=[
            ft.dropdown.Option(str(c.index), f"{c.index + 1}. {c.title}") for c in reader.chapters
        ],
        on_select=lambda e: go(int(e.control.value)),
    )
    prev_btn = ft.IconButton(
        ft.Icons.SKIP_PREVIOUS,
        tooltip="Vorheriges Kapitel",
        on_click=lambda e: go(rstate["idx"] - 1),
    )
    next_btn = ft.IconButton(
        ft.Icons.SKIP_NEXT, tooltip="Nächstes Kapitel", on_click=lambda e: go(rstate["idx"] + 1)
    )
    font_label = ft.Text("16 px", size=12, color=ft.Colors.ON_SURFACE_VARIANT)

    def go(idx: int) -> None:
        idx = max(0, min(len(reader.chapters) - 1, idx))
        rstate["idx"] = idx
        md.value = reader.chapter_markdown(idx)
        chapter_dd.value = str(idx)
        prev_btn.disabled = idx == 0
        next_btn.disabled = idx == len(reader.chapters) - 1
        md.update()
        chapter_dd.update()
        prev_btn.update()
        next_btn.update()
        page.run_task(scroll_col.scroll_to, offset=0, duration=0)

    def change_font(delta: int) -> None:
        rstate["font"] = max(12, min(28, rstate["font"] + delta))
        font_label.value = f"{rstate['font']} px"
        md.md_style_sheet = stylesheet()
        md.update()
        font_label.update()

    dlg = ft.AlertDialog(
        title=ft.Row(
            [
                ft.Icon(ft.Icons.MENU_BOOK, color=SEED),
                ft.Text(
                    b.title,
                    size=16,
                    weight=ft.FontWeight.BOLD,
                    expand=True,
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            ],
            spacing=8,
        ),
        content=ft.Container(
            width=880,
            height=620,
            content=ft.Column(
                [
                    ft.Row(
                        [
                            prev_btn,
                            chapter_dd,
                            next_btn,
                            ft.Container(expand=True),
                            ft.IconButton(
                                ft.Icons.REMOVE,
                                tooltip="Schrift kleiner",
                                on_click=lambda e: change_font(-2),
                            ),
                            font_label,
                            ft.IconButton(
                                ft.Icons.ADD,
                                tooltip="Schrift größer",
                                on_click=lambda e: change_font(2),
                            ),
                        ],
                        spacing=4,
                    ),
                    ft.Divider(height=8),
                    scroll_col,
                ],
                spacing=4,
            ),
        ),
        actions=[
            ft.TextButton(
                "Extern öffnen",
                icon=ft.Icons.OPEN_IN_NEW,
                on_click=lambda e: _open_external(b.path),
            ),
            ft.FilledButton("Schließen", on_click=lambda e: page.pop_dialog()),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )
    page.show_dialog(dlg)
    go(0)
