"""Gemeinsame UI-Helfer der Leseansicht."""

from __future__ import annotations

import flet as ft


def _update(control: ft.Control) -> None:
    """Update nur, wenn der Control am Page-Baum hängt (headless-tolerant)."""
    if getattr(control, "parent", None) is not None:
        control.update()
