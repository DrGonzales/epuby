"""Dialog zum Verwalten, Umbenennen und Löschen von Sammlungen (Todo 31)."""

from __future__ import annotations

from collections.abc import Callable

import flet as ft

from epuby.ui.components.collections.helpers import book_count, update_control
from epuby.ui.context import AppContext


def open_manage_collections_dialog(
    ctx: AppContext,
    on_changed: Callable[[], None] | None = None,
) -> None:
    """Öffnet „Sammlungen verwalten …“ zum Anlegen, Umbenennen und Löschen."""
    page, repo = ctx.page, ctx.lib.repo

    def changed() -> None:
        if on_changed is not None:
            on_changed()

    def close(e=None) -> None:
        page.pop_dialog()
        changed()

    error_text = ft.Text("", size=12, color=ft.Colors.ERROR, visible=False, selectable=True)
    list_col = ft.Column(spacing=8, scroll=ft.ScrollMode.AUTO, height=340)
    new_name_f = ft.TextField(
        label="Neue Sammlung",
        hint_text="Name der Sammlung",
        dense=True,
        expand=True,
        border=ft.OutlineInputBorder(border_radius=12),
    )

    def show_error(message: str) -> None:
        error_text.value = message
        error_text.visible = True
        update_control(error_text)

    def clear_error() -> None:
        error_text.value = ""
        error_text.visible = False
        update_control(error_text)

    def open_rename(collection_id: int, current: str) -> None:
        name_f = ft.TextField(
            label="Neuer Name",
            value=current,
            dense=True,
            border=ft.OutlineInputBorder(border_radius=12),
        )
        rename_error = ft.Text("", size=12, color=ft.Colors.ERROR, visible=False, selectable=True)

        def confirm_rename(e=None) -> None:
            try:
                repo.rename_collection(collection_id, name_f.value)
            except ValueError as exc:
                rename_error.value = str(exc)
                rename_error.visible = True
                update_control(rename_error)
                return
            page.pop_dialog()
            rebuild()
            changed()

        rename_dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Sammlung umbenennen"),
            content=ft.Column([name_f, rename_error], spacing=8, tight=True, width=380),
            actions=[
                ft.TextButton("Abbrechen", on_click=lambda e2: page.pop_dialog()),
                ft.FilledButton(
                    "Umbenennen",
                    icon=ft.Icons.DRIVE_FILE_RENAME_OUTLINE,
                    on_click=confirm_rename,
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.show_dialog(rename_dlg)

    def open_delete_confirm(collection_id: int, name: str, count: int) -> None:
        def confirm_delete(e=None) -> None:
            repo.delete_collection(collection_id)
            page.pop_dialog()
            rebuild()
            changed()

        confirm_dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text("Sammlung löschen?"),
            content=ft.Text(
                f"„{name}“ wird gelöscht. Es werden nur die Zuordnungen entfernt "
                f"({book_count(count)}), keine Bücher und keine EPUB-Dateien."
            ),
            actions=[
                ft.TextButton("Abbrechen", on_click=lambda e2: page.pop_dialog()),
                ft.FilledButton(
                    "Löschen",
                    icon=ft.Icons.DELETE,
                    on_click=confirm_delete,
                    style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR),
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )
        page.show_dialog(confirm_dlg)

    def build_row(c: dict) -> ft.Control:
        cid, name = int(c["id"]), str(c["name"])
        count = int(c["count"])
        return ft.Container(
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text(name, size=13, weight=ft.FontWeight.W_600),
                            ft.Text(
                                book_count(count),
                                size=11,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                        ],
                        spacing=2,
                        expand=True,
                        tight=True,
                    ),
                    ft.OutlinedButton(
                        "Umbenennen",
                        icon=ft.Icons.DRIVE_FILE_RENAME_OUTLINE,
                        on_click=lambda e: open_rename(cid, name),
                    ),
                    ft.TextButton(
                        "Löschen",
                        icon=ft.Icons.DELETE_OUTLINE,
                        on_click=lambda e: open_delete_confirm(cid, name, count),
                        style=ft.ButtonStyle(color=ft.Colors.ERROR),
                    ),
                ],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding.symmetric(horizontal=10, vertical=6),
        )

    def rebuild() -> None:
        collections = repo.list_collections()
        if not collections:
            list_col.controls = [
                ft.Text(
                    "Noch keine Sammlungen angelegt.",
                    size=12,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                )
            ]
        else:
            list_col.controls = [build_row(c) for c in collections]
        update_control(list_col)

    def create(e=None) -> None:
        try:
            repo.create_collection(new_name_f.value)
        except ValueError as exc:
            show_error(str(exc))
            return
        new_name_f.value = ""
        update_control(new_name_f)
        clear_error()
        rebuild()
        changed()

    input_row = ft.Row(
        [
            new_name_f,
            ft.FilledTonalButton("Anlegen", icon=ft.Icons.ADD, on_click=create),
        ],
        spacing=8,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )
    rebuild()
    content = ft.Column(
        [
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
        title=ft.Text("Sammlungen verwalten …"),
        content=content,
        actions=[ft.TextButton("Schließen", on_click=close)],
        actions_alignment=ft.MainAxisAlignment.END,
        data={"esc": close},
    )
    page.show_dialog(dlg)
