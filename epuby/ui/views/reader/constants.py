"""Konstanten und Breitenregeln der Leseansicht."""

from __future__ import annotations

SERIF = "Georgia"
SERIF_FALLBACK = ["Noto Serif", "DejaVu Serif", "Liberation Serif"]
SCHEMES = {"hell": "Hell", "sepia": "Sepia", "dunkel": "Dunkel"}
DEFAULT_WIDTH = 720
MIN_WIDTH = 480
MAX_WIDTH = 900
WIDTH_STEP = 20
DEFAULT_VIEWPORT = 600.0
CLICK_ZONE_WIDTH = 56
PAGE_SCROLL_DURATION = 180


def clamp_width(value: float | int) -> int:
    """Begrenzt die Lesebreite auf den erlaubten Bereich und rundet auf Schritte."""
    width = int(round(float(value) / WIDTH_STEP) * WIDTH_STEP)
    return max(MIN_WIDTH, min(MAX_WIDTH, width))
