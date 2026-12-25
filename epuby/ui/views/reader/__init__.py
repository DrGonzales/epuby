"""Leseansicht als Paket aus Layout, Darstellung, Tastatur und Navigation."""

from __future__ import annotations

from epuby.ui.views.reader.constants import (
    CLICK_ZONE_WIDTH,
    DEFAULT_VIEWPORT,
    DEFAULT_WIDTH,
    MAX_WIDTH,
    MIN_WIDTH,
    PAGE_SCROLL_DURATION,
    SCHEMES,
    SERIF,
    SERIF_FALLBACK,
    WIDTH_STEP,
    clamp_width,
)
from epuby.ui.views.reader.external import open_external
from epuby.ui.views.reader.view import ReaderView, open_reader

_clamp_width = clamp_width
_open_external = open_external

__all__ = [
    "CLICK_ZONE_WIDTH",
    "DEFAULT_VIEWPORT",
    "DEFAULT_WIDTH",
    "MAX_WIDTH",
    "MIN_WIDTH",
    "PAGE_SCROLL_DURATION",
    "ReaderView",
    "SCHEMES",
    "SERIF",
    "SERIF_FALLBACK",
    "WIDTH_STEP",
    "open_reader",
]
