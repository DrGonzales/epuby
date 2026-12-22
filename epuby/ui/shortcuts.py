"""Tastenkürzel: Normalisierung, Matching, Keymaps und Dialog-Kontextschutz.

Flet liefert globale ``KeyboardEvent``-Objekte an ``page.on_keyboard_event``.
Dieses Modul kapselt die reine Logik ohne Flet-Event-Schleife, damit Handler
und Tests dieselbe Keymap und dieselben Guards verwenden.
"""

from __future__ import annotations

from dataclasses import dataclass

import flet as ft

# Kanonische Tastennamen nach normalize_key()
_KEY_ALIASES = {
    "esc": "escape",
    "escape": "escape",
    "left": "arrowleft",
    "arrowleft": "arrowleft",
    "links": "arrowleft",
    "right": "arrowright",
    "arrowright": "arrowright",
    "rechts": "arrowright",
    "up": "arrowup",
    "arrowup": "arrowup",
    "hoch": "arrowup",
    "pfeilhoch": "arrowup",
    "down": "arrowdown",
    "arrowdown": "arrowdown",
    "runter": "arrowdown",
    "pfeilrunter": "arrowdown",
    "bildauf": "pageup",
    "pageup": "pageup",
    "bildab": "pagedown",
    "pagedown": "pagedown",
    "leertaste": "space",
    "space": "space",
    "+": "plus",
    "plus": "plus",
    "=": "plus",
    "add": "plus",
    "numpadadd": "plus",
    "-": "minus",
    "minus": "minus",
    "_": "minus",
    "subtract": "minus",
    "numpadsubtract": "minus",
    "del": "delete",
    "delete": "delete",
    "entf": "delete",
    "backspace": "backspace",
    "return": "enter",
    "enter": "enter",
}

_MODIFIER_ALIASES = {
    "strg": "ctrl",
    "ctrl": "ctrl",
    "control": "ctrl",
    "shift": "shift",
    "alt": "alt",
    "option": "alt",
    "meta": "meta",
    "cmd": "meta",
    "command": "meta",
    "win": "meta",
    "super": "meta",
}

_DISPLAY_KEYS = {
    "arrowleft": "Left",
    "arrowright": "Right",
    "arrowup": "Up",
    "arrowdown": "Down",
    "pageup": "PageUp",
    "pagedown": "PageDown",
    "space": "Space",
    "escape": "Esc",
    "delete": "Del",
    "backspace": "Backspace",
    "enter": "Enter",
    "plus": "Plus",
    "minus": "Minus",
}


def normalize_key(key: object) -> str:
    """Vereinheitlicht Tastenlabels (Layout-/Schreibweisen-tolerant)."""
    text = str(key or "")
    if text == " ":
        return "space"
    raw = text.replace(" ", "").casefold()
    if raw in _KEY_ALIASES:
        return _KEY_ALIASES[raw]
    if len(raw) > 1 and raw.startswith("numpad"):
        raw = raw.removeprefix("numpad")
        if raw in _KEY_ALIASES:
            return _KEY_ALIASES[raw]
    return raw


def parse_combo(combo: str) -> tuple[frozenset[str], str]:
    """Zerlegt eine Kürzel-Schreibweise in Modifier-Menge und kanonische Taste."""
    parts = [part for part in combo.replace(" ", "").split("+") if part]
    if not parts:
        raise ValueError("Leeres Tastenkürzel")
    modifiers: set[str] = set()
    key_part: str | None = None
    for part in parts:
        token = part.casefold()
        if token in _MODIFIER_ALIASES and key_part is None:
            modifiers.add(_MODIFIER_ALIASES[token])
        elif key_part is None:
            key_part = part
        else:
            raise ValueError(f"Ungültiges Tastenkürzel: {combo!r}")
    if key_part is None:
        raise ValueError(f"Tastenkürzel ohne Taste: {combo!r}")
    return frozenset(modifiers), normalize_key(key_part)


def _event_parts(event: object) -> tuple[frozenset[str], str]:
    modifiers = {
        name for name in ("ctrl", "shift", "alt", "meta") if bool(getattr(event, name, False))
    }
    return frozenset(modifiers), normalize_key(getattr(event, "key", ""))


def event_combo(event: object) -> str:
    """Lesbare Normalform eines Events, z. B. ``Ctrl+Shift+A``."""
    modifiers, key = _event_parts(event)
    names = [
        label
        for name, label in (
            ("ctrl", "Ctrl"),
            ("shift", "Shift"),
            ("alt", "Alt"),
            ("meta", "Meta"),
        )
        if name in modifiers
    ]
    key_label = _DISPLAY_KEYS.get(key, key.upper() if len(key) == 1 else key.title())
    return "+".join([*names, key_label])


def matches(event: object, combo: str) -> bool:
    """Prüft ein Event gegen ein Kürzel; Modifier müssen exakt passen.

    ``Plus``/``Minus`` tolerieren zusätzlich Shift (deutsches Layout) und die
    Tasten ``=``/``_``, die ``normalize_key`` bereits auf Plus/Minus abbildet.
    """
    try:
        expected_modifiers, expected_key = parse_combo(combo)
    except ValueError:
        return False
    modifiers, key = _event_parts(event)
    if expected_key in {"plus", "minus"}:
        return key == expected_key and modifiers - {"shift"} == expected_modifiers - {"shift"}
    return key == expected_key and modifiers == expected_modifiers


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


@dataclass(frozen=True)
class Shortcut:
    """Ein Keymap-Eintrag mit einer oder mehreren Tasten und Beschreibung."""

    keys: tuple[str, ...]
    description: str

    @property
    def combo(self) -> str:
        return " / ".join(self.keys)


LIBRARY_SHORTCUTS: tuple[Shortcut, ...] = (
    Shortcut(("Strg+F",), "Suche fokussieren"),
    Shortcut(("Strg+I",), "Importieren …"),
    Shortcut(("Strg+A",), "Alle sichtbaren auswählen"),
    Shortcut(("Esc",), "Auswahl aufheben"),
    Shortcut(("Strg+E",), "Auswahl exportieren …"),
    Shortcut(("Entf", "Backspace"), "Auswahl löschen (mit Rückfrage)"),
    Shortcut(("Enter",), "Detail öffnen (genau 1 ausgewählt)"),
    Shortcut(("F1",), "Tastenkürzel anzeigen"),
)

DIALOG_SHORTCUTS: tuple[Shortcut, ...] = (
    Shortcut(("Esc",), "Dialog schließen (übernimmt keine Änderungen)"),
)

DETAIL_SHORTCUTS: tuple[Shortcut, ...] = (Shortcut(("Strg+S",), "Metadaten speichern"),)

READER_SHORTCUTS: tuple[Shortcut, ...] = (
    Shortcut(("Bild auf", "Pfeil hoch"), "Vorherige Seite"),
    Shortcut(("Bild ab", "Leertaste", "Pfeil runter"), "Nächste Seite"),
    Shortcut(("Alt+Links",), "Vorheriges Kapitel"),
    Shortcut(("Alt+Rechts",), "Nächstes Kapitel"),
    Shortcut(("F11",), "Zen-Modus ein/aus"),
    Shortcut(("Esc",), "Zen-Modus beenden"),
    Shortcut(("Strg+Plus",), "Schrift größer"),
    Shortcut(("Strg+Minus",), "Schrift kleiner"),
    Shortcut(("Strg+Links",), "Lesebreite schmaler"),
    Shortcut(("Strg+Rechts",), "Lesebreite breiter"),
    Shortcut(("Strg+1",), "Farbschema: Hell"),
    Shortcut(("Strg+2",), "Farbschema: Sepia"),
    Shortcut(("Strg+3",), "Farbschema: Dunkel"),
    Shortcut(("Alt+Hoch",), "Temperatur wärmer"),
    Shortcut(("Alt+Runter",), "Temperatur kälter"),
    Shortcut(("F1",), "Tastenkürzel anzeigen"),
)
