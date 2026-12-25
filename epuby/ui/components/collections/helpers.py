"""Gemeinsame Helfer und Textformate der Sammlungsdialoge."""

from __future__ import annotations

import flet as ft


def update_control(control: ft.Control) -> None:
    """Update nur, wenn der Control am Page-Baum hängt (headless-tolerant)."""
    if getattr(control, "parent", None) is not None:
        control.update()


def book_count(n: int) -> str:
    return f"{n} Buch" if n == 1 else f"{n} Bücher"


def assign_status(assigned: int, total: int) -> tuple[str, bool, bool]:
    """Liefert Statuslabel sowie (alle zugeordnet, keines zugeordnet)."""
    all_assigned = total > 0 and assigned == total
    none_assigned = assigned == 0
    if all_assigned:
        return "alle zugeordnet", all_assigned, none_assigned
    if none_assigned:
        return "nicht zugeordnet", all_assigned, none_assigned
    return "teilweise zugeordnet", all_assigned, none_assigned
