"""Sammlungs-Dialoge: Bücher zuordnen sowie Sammlungen verwalten (Todo 31).

Beide Dialoge arbeiten direkt auf dem Repository und melden Änderungen über
``on_changed`` an die Bibliothek, damit Filter und Raster sofort folgen.
EPUB-Dateien und Buchmetadaten bleiben unverändert.
"""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from epuby.ui.context import AppContext


def _update(control: ft.Control) -> None:
    """Update nur, wenn der Control am Page-Baum hängt (headless-tolerant)."""
    if getattr(control, "parent", None) is not None:
        control.update()


def _book_count(n: int) -> str:
    return f"{n} Buch" if n == 1 else f"{n} Bücher"


def _assign_status(assigned: int, total: int) -> tuple[str, bool, bool]:
    """Liefert Statuslabel sowie (alle zugeordnet, keines zugeordnet)."""
    all_assigned = total > 0 and assigned == total
    none_assigned = assigned == 0
    if all_assigned:
        return "alle zugeordnet", all_assigned, none_assigned
    if none_assigned:
        return "nicht zugeordnet", all_assigned, none_assigned
    return "teilweise zugeordnet", all_assigned, none_assigned


def open_assign_collections_dialog(
    ctx: AppContext,
    books: list[object],
    on_changed: Callable[[], None] | None = None,
) -> None:
    """Öffnet „Zu Sammlung hinzufügen …“ für die übergebenen Bücher."""
    page, repo = ctx.page, ctx.lib.repo
    target_ids = list(dict.fromkeys(int(b.id) for b in books))
    target_set = set(target_ids)

    def changed() -> None:
        if on_changed is not None:
            on_changed()

    def close(e=None) -> None:
        page.pop_dialog()
        changed()

    collections = repo.list_collections()
    if not collections:
        content = ft.Column(
            [
                ft.Text(
                    "Noch keine Sammlungen angelegt.",
                    size=13,
                    weight=ft.FontWeight.W_600,
                ),
                ft.Text(
                    "Lege zuerst über „Sammlungen verwalten …“ in der Toolbar eine Sammlung an.",
                    size=12,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                ),
            ],
            spacing=8,
            tight=True,
            width=460,
        )
    else:

        def build_row(c: dict) -> ft.Control:
            cid = int(c["id"])
            name_text = ft.Text(c["name"], size=13, weight=ft.FontWeight.W_600)
            status_text = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT)
            count_text = ft.Text(size=12, color=ft.Colors.ON_SURFACE_VARIANT)
            add_btn = ft.FilledTonalButton("Hinzufügen", icon=ft.Icons.ADD)
            remove_btn = ft.OutlinedButton("Entfernen", icon=ft.Icons.REMOVE)

            def sync() -> None:
                member_ids = repo.collection_book_ids(cid)
                assigned = len(member_ids & target_set)
                status, all_assigned, none_assigned = _assign_status(assigned, len(target_ids))
                name_text.value = next(
                    (item["name"] for item in repo.list_collections() if int(item["id"]) == cid),
                    name_text.value,
                )
                status_text.value = status
                count_text.value = _book_count(len(member_ids))
                add_btn.disabled = all_assigned
                remove_btn.disabled = none_assigned
                for control in (name_text, status_text, count_text, add_btn, remove_btn):
                    _update(control)

            def add(e=None) -> None:
                repo.add_books_to_collection(cid, target_ids)
                sync()
                changed()

            def remove(e=None) -> None:
                repo.remove_books_from_collection(cid, target_ids)
                sync()
                changed()

            add_btn.on_click = add
            remove_btn.on_click = remove
            sync()
            return ft.Container(
                content=ft.Row(
                    [
                        ft.Column(
                            [name_text, status_text, count_text],
                            spacing=2,
                            expand=True,
                            tight=True,
                        ),
                        add_btn,
                        remove_btn,
                    ],
                    spacing=8,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                padding=ft.Padding.symmetric(horizontal=10, vertical=8),
            )

        rows = [build_row(c) for c in collections]
        content = ft.Column(
            [
                ft.Text(
                    f"Zuordnung für {_book_count(len(target_ids))}.",
                    size=12,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                ),
                ft.Column(rows, spacing=6, scroll=ft.ScrollMode.AUTO, height=360),
            ],
            spacing=10,
            tight=True,
            width=520,
        )

    dlg = ft.AlertDialog(
        modal=True,
        title=ft.Text("Zu Sammlung hinzufügen …"),
        content=content,
        actions=[ft.TextButton("Schließen", on_click=close)],
        actions_alignment=ft.MainAxisAlignment.END,
        data={"esc": close},
    )
    page.show_dialog(dlg)
