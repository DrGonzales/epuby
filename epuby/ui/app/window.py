"""Fenstergröße und Fensterereignisse an das Repository anbinden."""

from __future__ import annotations

import logging
from collections.abc import Callable

import flet as ft

from epuby.core.window import (
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
    MIN_HEIGHT,
    MIN_WIDTH,
    load_window_size,
    save_window_size,
)

log = logging.getLogger(__name__)


def apply_window_size(window: object, repo: object) -> None:
    """Wendet die gespeicherte Größe (oder den Standard) samt Mindestmaß an."""
    try:
        width, height = load_window_size(repo)
    except Exception:
        log.exception("Fenstergröße konnte nicht geladen werden")
        width, height = DEFAULT_WIDTH, DEFAULT_HEIGHT
    window.width = width
    window.height = height
    window.min_width = MIN_WIDTH
    window.min_height = MIN_HEIGHT


def build_window_event_handler(
    window: object, get_repo: Callable[[], object]
) -> Callable[[object], None]:
    """Speichert Größenänderungen/Schließen, außer im Vollbild-/Minimiert-/Maximiertzustand."""

    def on_event(e: object) -> None:
        if getattr(e, "type", None) not in (
            ft.WindowEventType.RESIZED,
            ft.WindowEventType.CLOSE,
        ):
            return
        try:
            if (
                bool(getattr(window, "full_screen", False))
                or bool(getattr(window, "minimized", False))
                or bool(getattr(window, "maximized", False))
            ):
                return
            save_window_size(
                get_repo(),
                getattr(window, "width", None),
                getattr(window, "height", None),
            )
        except Exception:
            log.exception("Fenstergröße konnte nicht gespeichert werden")

    return on_event
