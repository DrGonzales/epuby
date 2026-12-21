"""Detail-Dialog: Metadaten bearbeiten (nur DB), Export, Lesen, Speichern, Löschen."""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import datetime, timezone

import flet as ft

from epuby.core.authors import format_authors, parse_authors
from epuby.core.library import Book
from epuby.ui.context import AppContext
from epuby.ui.shortcuts import active_dialog, handle_dialog_escape, matches
from epuby.ui.views.reader import open_reader


def format_exported(value: str) -> str:
    """UTC-Zeitstempel aus der DB als lokale Zeit; „–“ wenn nie exportiert."""
    if not value:
        return "–"
    try:
        ts = datetime.fromisoformat(value.replace(" ", "T"))
    except ValueError:
        return value
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return ts.astimezone().strftime("%d.%m.%Y %H:%M")


def open_detail(
    ctx: AppContext,
    b: Book,
    on_changed: Callable[[], None],
    on_read: Callable[[Book], None] | None = None,
    on_closed: Callable[[], None] | None = None,
) -> None:
    """Zeigt den Detail-Dialog; on_changed nach Speichern/Löschen, on_read beim Lesen."""
    page, lib = ctx.page, ctx.lib
    prev_keyboard = getattr(page, "on_keyboard_event", None)
    detail_keyboard = None
    restored = False
    closed_notified = False

    def restore_keyboard() -> None:
        nonlocal restored
        if restored:
            return
        restored = True
        if getattr(page, "on_keyboard_event", None) is detail_keyboard:
            page.on_keyboard_event = prev_keyboard

    def notify_closed() -> None:
        nonlocal closed_notified
        if closed_notified or on_closed is None:
            return
        closed_notified = True
        on_closed()

    # Metadaten nutzen die Fensterhöhe: Scrollleiste erst, wenn wirklich nötig
    win_h = getattr(getattr(page, "window", None), "height", None) or 860
    body_h = max(360, min(640, int(win_h) - 230))

    title_f = ft.TextField(label="Titel", value=b.title, dense=True)
    authors_f = ft.TextField(
        label="Autor(en), mit Semikolon getrennt",
        value=format_authors(b.authors),
        dense=True,
    )
    series_f = ft.TextField(label="Serie", value=b.series, dense=True)
    tags_f = ft.TextField(label="Tags, kommagetrennt", value=", ".join(b.tags), dense=True)

    ids = "; ".join(f"{i['scheme']}: {i['value']}" for i in b.identifiers)
    desc = re.sub(r"<[^>]+>", " ", b.description)
    desc = re.sub(r"\s+", " ", desc).strip()

    def info_row(label: str, value: str) -> ft.Control:
        return info_row_control(label, ft.Text(value or "–", size=12, expand=True, selectable=True))

    def info_row_control(label: str, value: ft.Control) -> ft.Control:
        return ft.Row(
            [
                ft.Text(label, size=12, width=120, color=ft.Colors.ON_SURFACE_VARIANT),
                value,
            ],
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.START,
        )

    exported_value = ft.Text(
        format_exported(b.last_exported), size=12, expand=True, selectable=True
    )

    details = ft.Column(
        [
            ft.Text("Metadaten bearbeiten", size=13, weight=ft.FontWeight.BOLD),
            title_f,
            authors_f,
            series_f,
            tags_f,
            ft.Divider(height=16),
            ft.Text("Datei-Infos (schreibgeschützt)", size=13, weight=ft.FontWeight.BOLD),
            info_row("Verlag", "; ".join(b.publisher)),
            info_row("Datum", b.pubdate),
            info_row("Sprache", b.language),
            info_row("Sammlungen", ", ".join(lib.repo.collections_for_book(b.id))),
            info_row("Identifier", ids),
            info_row("Datei", b.path.name),
            info_row("Ordner", str(b.path.parent)),
            info_row("Größe", f"{b.size_mb:.1f} MB"),
            info_row_control("Zuletzt exportiert", exported_value),
            *(
                [info_row("Beschreibung", desc[:600] + ("…" if len(desc) > 600 else ""))]
                if desc
                else []
            ),
        ],
        spacing=8,
        scroll=ft.ScrollMode.AUTO,
        height=body_h,
        expand=True,
    )

    cover_col = ft.Column(
        [
            ft.Container(
                width=220,
                height=330,
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                border_radius=12,
                content=(
                    ft.Image(src=b.cover_src, fit=ft.BoxFit.COVER, expand=True, cache_width=400)
                    if b.has_cover
                    else ft.Container(
                        bgcolor=ft.Colors.with_opacity(0.08, ft.Colors.ON_SURFACE),
                        alignment=ft.Alignment.CENTER,
                        content=ft.Icon(ft.Icons.BOOK, size=64),
                    )
                ),
            ),
            ft.Text(
                f"{b.size_mb:.1f} MB · {b.language.upper()}",
                size=11,
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
        ],
        spacing=8,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )

    def save(e=None) -> None:
        title = title_f.value.strip() or b.title
        authors = parse_authors(authors_f.value)
        series = series_f.value.strip()
        tags = [t.strip() for t in tags_f.value.split(",") if t.strip()]
        lib.save_edits(b.id, title, authors, series, tags)
        restore_keyboard()
        page.pop_dialog()
        notify_closed()
        on_changed()
        ctx.snack(f"„{title}“ in der Datenbank gespeichert")

    def read(e=None) -> None:
        restore_keyboard()
        page.pop_dialog()
        if on_read is not None:
            on_read(b)
        else:
            open_reader(ctx, b)

    def close(e=None) -> None:
        restore_keyboard()
        page.pop_dialog()
        notify_closed()

    async def do_export(e) -> None:
        target = await ctx.export_book(b)
        if not target:
            return
        fresh = lib.get(b.id)
        exported_value.value = format_exported(fresh.last_exported if fresh else b.last_exported)
        if exported_value.parent is not None:
            exported_value.update()

    def confirm_delete(e) -> None:
        def do_delete(e2=None) -> None:
            trash_path = lib.delete(b)
            restore_keyboard()
            page.pop_dialog()  # Rückfrage schließen
            page.pop_dialog()  # Detail-Dialog schließen
            notify_closed()
            on_changed()
            ctx.snack(f"„{b.title}“ gelöscht – wiederherstellbar in {trash_path.parent}")

        confirm = ft.AlertDialog(
            modal=True,
            title=ft.Text("Buch löschen?"),
            content=ft.Text(
                f"„{b.title}“ wird aus der Bibliothek entfernt. Die EPUB-Datei wandert "
                f"in den Papierkorb ({lib.archive_dir / '.trash'}) und kann von dort "
                "wiederhergestellt werden."
            ),
            actions=[
                ft.TextButton("Abbrechen", on_click=lambda e: page.pop_dialog()),
                ft.FilledButton(
                    "Löschen",
                    icon=ft.Icons.DELETE,
                    on_click=do_delete,
                    style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR),
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.show_dialog(confirm)

    # Buttons als explizite Reihe am Ende des Inhalts (kein Umbruch wie in actions)
    button_row = ft.Row(
        [
            ft.TextButton(
                "Löschen",
                icon=ft.Icons.DELETE_OUTLINE,
                on_click=confirm_delete,
                style=ft.ButtonStyle(color=ft.Colors.ERROR),
            ),
            ft.Container(expand=True),
            ft.TextButton("Zurück", icon=ft.Icons.ARROW_BACK, on_click=close),
            ft.OutlinedButton("Exportieren …", icon=ft.Icons.DOWNLOAD, on_click=do_export),
            ft.FilledTonalButton("Lesen", icon=ft.Icons.MENU_BOOK, on_click=read),
            ft.FilledButton(
                "Speichern",
                icon=ft.Icons.SAVE,
                tooltip="Speichern (Strg+S)",
                on_click=save,
            ),
        ],
        spacing=8,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    dlg = ft.AlertDialog(
        modal=True,
        title=ft.Text(b.title, size=18, weight=ft.FontWeight.BOLD),
        content=ft.Container(
            width=920,
            content=ft.Column(
                [
                    ft.Row(
                        [cover_col, ft.Container(width=24), details],
                        vertical_alignment=ft.CrossAxisAlignment.START,
                        spacing=0,
                    ),
                    button_row,
                ],
                spacing=14,
            ),
        ),
        on_dismiss=lambda e: (restore_keyboard(), notify_closed()),
        data={"esc": close},
    )

    def on_keyboard(e) -> None:
        if handle_dialog_escape(page, e):
            return
        if active_dialog(page) is dlg and matches(e, "Strg+S"):
            save(None)

    detail_keyboard = on_keyboard
    page.show_dialog(dlg)
    page.on_keyboard_event = detail_keyboard
