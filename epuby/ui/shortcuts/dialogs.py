"""Dialog-Kontextschutz für globale Tastaturhandler."""

from __future__ import annotations

import flet as ft

from epuby.ui.shortcuts.keys import matches


def active_dialog(page: object) -> ft.AlertDialog | None:
    """Liefert den obersten offenen ``AlertDialog`` (Snackbars ignorieren)."""
    dialogs = getattr(page, "_dialogs", None)
    controls = getattr(dialogs, "controls", None)
    if controls is not None:
        candidates = [dialog for dialog in reversed(controls) if getattr(dialog, "open", False)]
    else:
        candidates = list(reversed(getattr(page, "dialogs", None) or []))
    for dialog in candidates:
        if isinstance(dialog, ft.AlertDialog):
            return dialog
    return None


def is_dialog_open(page: object) -> bool:
    """True, solange ein modaler AlertDialog die Tastatur beansprucht."""
    return active_dialog(page) is not None


def handle_dialog_escape(page: object, event: object) -> bool:
    """Schließt bei ``Esc`` den obersten Dialog; True, wenn ``Esc`` verbraucht wurde.

    Dialoge können in ``dialog.data["esc"]`` einen eigenen Schließen-Callback
    tragen oder mit ``False`` von ``Esc`` ausgenommen werden. Ohne Eintrag wird
    wie bei „Abbrechen“/„Schließen“ ``page.pop_dialog()`` aufgerufen.
    """
    if not matches(event, "Esc"):
        return False
    dialog = active_dialog(page)
    if dialog is None:
        return False
    data = getattr(dialog, "data", None)
    action = data.get("esc", None) if isinstance(data, dict) and "esc" in data else None
    if action is False:
        return True
    if callable(action):
        action()
    else:
        page.pop_dialog()
    return True
