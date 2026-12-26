"""Deklaration der Tastenkürzel je Ansicht und Dialog."""

from __future__ import annotations

from dataclasses import dataclass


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
