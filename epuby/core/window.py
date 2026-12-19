"""Fenstergröße: Laden, Validieren, Begrenzen und Speichern.

Framework-freie Logik für die Persistenz der letzten Fenstergröße in der
``settings``-Tabelle (``window.width``/``window.height``). Fehlende oder
ungültige Werte fallen auf die Standardgröße zurück; gültige Werte unter dem
Mindestmaß werden angehoben.
"""

from __future__ import annotations

import math
from typing import TypeAlias

DEFAULT_WIDTH = 1280
DEFAULT_HEIGHT = 860
MIN_WIDTH = 960
MIN_HEIGHT = 620

SETTING_WIDTH = "window.width"
SETTING_HEIGHT = "window.height"

Dimension: TypeAlias = int | float


def is_valid_dimension(value: object) -> bool:
    """True für endliche, positive Zahlen (auch numerische Strings)."""
    if isinstance(value, bool) or value is None:
        return False
    try:
        number = float(value)
    except (TypeError, ValueError):
        return False
    return math.isfinite(number) and number > 0


def _normalize(value: float) -> Dimension:
    return int(value) if value.is_integer() else value


def _parse_dimension(raw: object, default: int) -> Dimension:
    if not is_valid_dimension(raw):
        return default
    return _normalize(float(raw))


def _format_dimension(value: Dimension) -> str:
    return str(value)


def clamp_size(width: Dimension, height: Dimension) -> tuple[Dimension, Dimension]:
    """Hebt eine gültige Größe auf das Mindestmaß an."""
    return max(MIN_WIDTH, width), max(MIN_HEIGHT, height)


def load_window_size(repo: object) -> tuple[Dimension, Dimension]:
    """Liest die gespeicherte Größe oder liefert 1280×860 (mindestens 960×620)."""
    width = _parse_dimension(repo.get_setting(SETTING_WIDTH), DEFAULT_WIDTH)
    height = _parse_dimension(repo.get_setting(SETTING_HEIGHT), DEFAULT_HEIGHT)
    return clamp_size(width, height)


def save_window_size(repo: object, width: object, height: object) -> bool:
    """Speichert gültige Maße (mindestens 960×620); ungültige werden ignoriert."""
    if not (is_valid_dimension(width) and is_valid_dimension(height)):
        return False
    clamped_width, clamped_height = clamp_size(_normalize(float(width)), _normalize(float(height)))
    repo.set_setting(SETTING_WIDTH, _format_dimension(clamped_width))
    repo.set_setting(SETTING_HEIGHT, _format_dimension(clamped_height))
    return True
