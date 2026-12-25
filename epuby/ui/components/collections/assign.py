"""Dialog zum Zuordnen von Büchern zu Sammlungen (Todo 31)."""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from epuby.ui.components.collections.helpers import (
    assign_status,
    book_count,
    update_control,
)
from epuby.ui.context import AppContext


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

    error_text = ft.Text("", size=12, color=ft.Colors.ERROR, visible=False, selectable=True)
    new_name_f = ft.TextField(
        label="Neue Sammlung",
        hint_text="Name der Sammlung",
        dense=True,
        expand=True,
        border=ft.OutlineInputBorder(border_radius=12),
    )
    list_col = ft.Column(spacing=6, scroll=ft.ScrollMode.AUTO, height=300)

    def show_error(message: str) -> None:
        error_text.value = message
        error_text.visible = True
        update_control(error_text)

    def clear_error() -> None:
        error_text.value = ""
        error_text.visible = False
        update_control(error_text)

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
            status, all_assigned, none_assigned = assign_status(assigned, len(target_ids))
            status_text.value = status
            count_text.value = book_count(len(member_ids))
            add_btn.disabled = all_assigned
            remove_btn.disabled = none_assigned
            for control in (status_text, count_text, add_btn, remove_btn):
                update_control(control)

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

    def rebuild() -> None:
        collections = repo.list_collections()
        if collections:
            list_col.controls = [build_row(c) for c in collections]
        else:
            list_col.controls = [
                ft.Column(
                    [
                        ft.Text(
                            "Noch keine Sammlungen angelegt.",
                            size=12,
                            weight=ft.FontWeight.W_600,
                        ),
                        ft.Text(
                            "Lege oben direkt eine an oder verwalte sie über "
                            "„Sammlungen verwalten …“ in der Toolbar.",
                            size=11,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                    ],
                    spacing=2,
                    tight=True,
                )
            ]
        update_control(list_col)

    def create(e=None) -> None:
        try:
            collection_id = repo.create_collection(new_name_f.value)
        except ValueError as exc:
            show_error(str(exc))
            return
        repo.add_books_to_collection(collection_id, target_ids)
        new_name_f.value = ""
        update_control(new_name_f)
        clear_error()
        rebuild()
        changed()

    new_name_f.on_submit = create
    input_row = ft.Row(
        [
            new_name_f,
            ft.FilledTonalButton(
                "Anlegen & hinzufügen",
                icon=ft.Icons.ADD,
                on_click=create,
            ),
        ],
        spacing=8,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )
    rebuild()
    content = ft.Column(
        [
            ft.Text(
                f"Zuordnung für {book_count(len(target_ids))}.",
                size=12,
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            input_row,
            error_text,
            ft.Divider(height=8),
            list_col,
        ],
        spacing=8,
        tight=True,
        width=560,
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
