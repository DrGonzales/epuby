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
        _update(error_text)

    def clear_error() -> None:
        error_text.value = ""
        error_text.visible = False
        _update(error_text)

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
            status_text.value = status
            count_text.value = _book_count(len(member_ids))
            add_btn.disabled = all_assigned
            remove_btn.disabled = none_assigned
            for control in (status_text, count_text, add_btn, remove_btn):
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
        _update(list_col)

    def create(e=None) -> None:
        try:
            collection_id = repo.create_collection(new_name_f.value)
        except ValueError as exc:
            show_error(str(exc))
            return
        repo.add_books_to_collection(collection_id, target_ids)
        new_name_f.value = ""
        _update(new_name_f)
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
                f"Zuordnung für {_book_count(len(target_ids))}.",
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
        _update(error_text)

    def clear_error() -> None:
        error_text.value = ""
        error_text.visible = False
        _update(error_text)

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
                _update(rename_error)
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
                f"({_book_count(count)}), keine Bücher und keine EPUB-Dateien."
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
                                _book_count(count),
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
        _update(list_col)

    def create(e=None) -> None:
        try:
            repo.create_collection(new_name_f.value)
        except ValueError as exc:
            show_error(str(exc))
            return
        new_name_f.value = ""
        _update(new_name_f)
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
