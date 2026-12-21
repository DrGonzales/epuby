"""Framework-freie Auswahl-, Anker- und Doppelklicklogik der Bibliothek.

Die Maus-Events von Flet liefern keine Modifier-Flags; diese Module halten den
Modifier-Zustand, die Auswahlmenge samt Anker und die Doppelklick-Erkennung
unabhängig von der UI und der Uhrzeit (injizierbare Zeitstempel).
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

DOUBLE_CLICK_SECONDS = 0.4


def _modifier_token(key: object) -> str | None:
    """Ordnet Key-Namen der gedrückten Modifier-Taste zu (Links/Rechts-tolerant)."""
    raw = str(key or "").strip().casefold()
    compact = "".join(char for char in raw if char.isalnum())
    if compact.startswith(("control", "ctrl")):
        return "ctrl"
    if compact.startswith("shift"):
        return "shift"
    if compact.startswith(("alt", "option")):
        return "alt"
    if compact.startswith(("meta", "cmd", "command", "super", "win")):
        return "meta"
    return None


@dataclass
class ModifierState:
    """Aktuell gedrückte Modifier, gespeist aus Key-Down/Key-Up der UI."""

    pressed: set[str] = field(default_factory=set)

    @property
    def ctrl(self) -> bool:
        return "ctrl" in self.pressed

    @property
    def shift(self) -> bool:
        return "shift" in self.pressed

    @property
    def alt(self) -> bool:
        return "alt" in self.pressed

    @property
    def meta(self) -> bool:
        return "meta" in self.pressed

    def key_down(self, key: object) -> None:
        token = _modifier_token(key)
        if token is not None:
            self.pressed.add(token)

    def key_up(self, key: object) -> None:
        token = _modifier_token(key)
        if token is not None:
            self.pressed.discard(token)

    def sync(
        self,
        *,
        ctrl: bool = False,
        shift: bool = False,
        alt: bool = False,
        meta: bool = False,
    ) -> None:
        """Setzt den Modifier-Zustand aus den Flags eines Page-Key-Down-Events."""
        self.pressed = {
            name
            for name, active in (("ctrl", ctrl), ("shift", shift), ("alt", alt), ("meta", meta))
            if active
        }

    def reset(self) -> None:
        self.pressed.clear()


@dataclass
class SelectionState:
    """Ausgewählte Buch-IDs plus Anker für Shift-Bereiche."""

    selected: set[int] = field(default_factory=set)
    anchor_id: int | None = None

    def select_only(self, book_id: int) -> None:
        self.selected.clear()
        self.selected.add(book_id)
        self.anchor_id = book_id

    def toggle(self, book_id: int) -> bool:
        """Schaltet ein Buch um und setzt den Anker auf das angeklickte Buch."""
        if book_id in self.selected:
            self.selected.remove(book_id)
            visible = False
        else:
            self.selected.add(book_id)
            visible = True
        self.anchor_id = book_id
        return visible

    def select_range(self, visible_ids: Sequence[int], book_id: int) -> None:
        """Wählt den Bereich vom sichtbaren Anker bis book_id einschließlich."""
        order = list(visible_ids)
        anchor = self.anchor_id
        if anchor is None or anchor not in order or book_id not in order:
            self.select_only(book_id)
            return
        anchor_index = order.index(anchor)
        click_index = order.index(book_id)
        low, high = sorted((anchor_index, click_index))
        self.selected.clear()
        self.selected.update(order[low : high + 1])

    def select_many(self, book_ids: Iterable[int]) -> None:
        self.selected.update(book_ids)

    def clear(self) -> None:
        self.selected.clear()
        self.anchor_id = None

    def prune(self, existing_ids: Iterable[int]) -> None:
        """Entfernt gelöschte IDs und bereinigt einen gelöschten Anker."""
        existing = set(existing_ids)
        self.selected.intersection_update(existing)
        if self.anchor_id is not None and self.anchor_id not in existing:
            self.anchor_id = None


@dataclass
class DoubleClickTracker:
    """Erkennt zwei Primärklicks auf dasselbe Buch innerhalb des Zeitfensters."""

    threshold: float = DOUBLE_CLICK_SECONDS
    last_book_id: int | None = None
    last_time: float | None = None

    def reset(self) -> None:
        self.last_book_id = None
        self.last_time = None

    def register(self, book_id: int, now: float, *, modified: bool = False) -> bool:
        """Registriert einen Klick; True nur beim zweiten Klick im Zeitfenster."""
        if modified:
            self.reset()
            return False
        if self.last_book_id == book_id and self.last_time is not None:
            elapsed = now - self.last_time
            if 0 <= elapsed <= self.threshold:
                self.reset()
                return True
        self.last_book_id = book_id
        self.last_time = now
        return False


def resolve_primary(
    selection: SelectionState,
    book_id: int,
    visible_ids: Sequence[int],
    modifiers: ModifierState,
    double_click: DoubleClickTracker,
    now: float,
) -> bool:
    """Wendet einen Primärklick an; True bedeutet „Detail-Editor öffnen“.

    Der Doppelklick wird vor der Auswahlgeste geprüft und ändert die Auswahl
    nicht erneut (der erste Klick hat sie bereits unmittelbar angewendet).
    """
    modified = modifiers.ctrl or modifiers.shift
    if double_click.register(book_id, now, modified=modified):
        return True
    if modifiers.ctrl:
        selection.toggle(book_id)
    elif modifiers.shift:
        selection.select_range(visible_ids, book_id)
    else:
        selection.select_only(book_id)
    return False
