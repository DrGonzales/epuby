"""Tastenkürzel als Paket aus Keys, Dialogschutz und Keymaps.

Flet liefert globale ``KeyboardEvent``-Objekte an ``page.on_keyboard_event``.
Dieses Paket kapselt die reine Logik ohne Flet-Event-Schleife, damit Handler
und Tests dieselbe Keymap und dieselben Guards verwenden.
"""

from __future__ import annotations

from epuby.ui.shortcuts.definitions import (
    DETAIL_SHORTCUTS,
    DIALOG_SHORTCUTS,
    LIBRARY_SHORTCUTS,
    READER_SHORTCUTS,
    Shortcut,
)
from epuby.ui.shortcuts.dialogs import active_dialog, handle_dialog_escape, is_dialog_open
from epuby.ui.shortcuts.keys import _DISPLAY_KEYS as _DISPLAY_KEYS
from epuby.ui.shortcuts.keys import _KEY_ALIASES as _KEY_ALIASES
from epuby.ui.shortcuts.keys import _MODIFIER_ALIASES as _MODIFIER_ALIASES
from epuby.ui.shortcuts.keys import event_combo, matches, normalize_key, parse_combo

__all__ = [
    "DETAIL_SHORTCUTS",
    "DIALOG_SHORTCUTS",
    "LIBRARY_SHORTCUTS",
    "READER_SHORTCUTS",
    "Shortcut",
    "active_dialog",
    "event_combo",
    "handle_dialog_escape",
    "is_dialog_open",
    "matches",
    "normalize_key",
    "parse_combo",
]
