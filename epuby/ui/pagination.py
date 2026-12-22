"""Framework-freie Seitenlogik des Readers.

Die Seitenhöhe entspricht der sichtbaren Lesefläche (Viewport); die Anzahl der
Seiten je Kapitel ergibt sich aus der tatsächlich gerenderten Inhaltshöhe.
Blättern läuft über Kapitelgrenzen hinweg bis zu den Buchgrenzen.
"""

from __future__ import annotations

import math
from collections.abc import Sequence


def page_count(extent: float, viewport: float) -> int:
    """Anzahl der Seiten für eine gemessene Inhaltshöhe (mindestens 1)."""
    if viewport <= 0:
        return 1
    return max(1, math.ceil(max(0.0, float(extent)) / float(viewport)))


def page_offset(page: int, viewport: float) -> float:
    """Scroll-Offset der Seite ``page`` (0-basiert)."""
    return max(0, int(page)) * max(0.0, float(viewport))


def page_from_offset(offset: float, viewport: float) -> int:
    """Nächste Seite zu einem gemessenen Scroll-Offset (0-basiert)."""
    if viewport <= 0:
        return 0
    return max(0, round(max(0.0, float(offset)) / float(viewport)))


def clamp_page(page: int, count: int) -> int:
    """Begrenzt eine Seitenzahl auf den gültigen Bereich ``0 .. count - 1``."""
    return max(0, min(max(0, int(page)), max(1, int(count)) - 1))


def next_position(chapter: int, page: int, counts: Sequence[int]) -> tuple[int, int] | None:
    """Nächste Position über Kapitelgrenzen hinweg; ``None`` am Buchende."""
    if not counts:
        return None
    idx = max(0, min(len(counts) - 1, int(chapter)))
    current = max(1, int(counts[idx]))
    if int(page) + 1 < current:
        return idx, int(page) + 1
    for following in range(idx + 1, len(counts)):
        if int(counts[following]) > 0:
            return following, 0
    return None


def prev_position(chapter: int, page: int, counts: Sequence[int]) -> tuple[int, int] | None:
    """Vorherige Position über Kapitelgrenzen hinweg; ``None`` am Buchanfang."""
    if not counts:
        return None
    idx = max(0, min(len(counts) - 1, int(chapter)))
    if int(page) > 0:
        return idx, int(page) - 1
    for preceding in range(idx - 1, -1, -1):
        if int(counts[preceding]) > 0:
            return preceding, max(1, int(counts[preceding])) - 1
    return None


def page_label(page: int, count: int) -> str:
    """Menschlich lesbare Seitenanzeige (1-basiert)."""
    return f"Seite {clamp_page(page, count) + 1} von {max(1, int(count))}"
