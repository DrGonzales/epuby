"""Schlanker Modifier-Begleiter für die Bibliothek (Strg/Shift/Alt/Meta).

``TapEvent`` in Flet 1.1.4 trägt keine Modifier-Flags. Ein ``KeyboardListener``
liefert dagegen echte Key-Down-/Key-Up-Ereignisse. Er wird hier nur als 1×1-
Begleiter gemountet und nie um Kacheln, Listen oder den Reader-Inhalt gelegt,
damit der bekannte Layout-/Transform-Befund des Readers nicht greift.
"""

from __future__ import annotations

import flet as ft

from epuby.ui.selection import ModifierState


class ModifierTracker:
    """Verdrahtet einen fokussierbaren ``KeyboardListener`` mit ``ModifierState``."""

    def __init__(self, modifiers: ModifierState | None = None) -> None:
        self.modifiers = modifiers or ModifierState()
        self.control = ft.KeyboardListener(
            autofocus=True,
            on_key_down=self.on_key_down,
            on_key_up=self.on_key_up,
            content=ft.Container(width=1, height=1),
        )

    def on_key_down(self, e: object) -> None:
        self.modifiers.key_down(getattr(e, "key", None))

    def on_key_up(self, e: object) -> None:
        self.modifiers.key_up(getattr(e, "key", None))

    def sync(self, event: object) -> None:
        """Synchronisiert den Zustand mit den Flags eines Page-Key-Down-Events."""
        self.modifiers.sync(
            ctrl=bool(getattr(event, "ctrl", False)),
            shift=bool(getattr(event, "shift", False)),
            alt=bool(getattr(event, "alt", False)),
            meta=bool(getattr(event, "meta", False)),
        )
        # Ein Modifier-Key selbst bleibt auch dann gedrückt, wenn das Event
        # seine eigenen Flags (noch) nicht setzt.
        self.on_key_down(event)

    def reset(self) -> None:
        self.modifiers.reset()

    async def focus_async(self) -> None:
        try:
            await self.control.focus()
        except RuntimeError:
            # Headless/Stub-Page: Control hängt nicht am Page-Baum.
            pass

    def focus(self, page: object) -> None:
        """Fokussiert den Begleiter über ``page.run_task`` (nicht blockierend)."""
        run_task = getattr(page, "run_task", None)
        if callable(run_task):
            run_task(self.focus_async)
