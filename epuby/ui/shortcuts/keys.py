"""Tastennormalisierung, Kürzel-Parsing und Event-Matching."""

from __future__ import annotations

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
