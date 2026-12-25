"""Sammlungs-Dialoge als Paket aus Zuordnung und Verwaltung (Todo 31)."""

from __future__ import annotations

from epuby.ui.components.collections.assign import open_assign_collections_dialog
from epuby.ui.components.collections.helpers import (
    assign_status,
    book_count,
    update_control,
)
from epuby.ui.components.collections.manage import open_manage_collections_dialog

_update = update_control
_book_count = book_count
_assign_status = assign_status

__all__ = ["open_assign_collections_dialog", "open_manage_collections_dialog"]
