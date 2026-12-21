# Proposal

## Why

Die Mehrfachauswahl ist heute an einen eigenen Auswahl-Modus mit Checkboxen
gebunden (Todo 10 aus Phase C). Für alltägliche Bibliotheksarbeit ist das
hakelig: Erst der Modus-Umschalter macht Klicks zu Auswahlklicks, die
Filter-Toolbar verschwindet dabei, und der doppelte Klick auf eine Kachel öffnet
nicht wie gewohnt den Detail-Editor. Der Wunsch aus `todo_2.md`
(„Mehrfachauswahl überarbeiten“) ist deshalb eine direkte Desktop-Auswahl mit
`Strg`-/`Shift`-Mausklick und Doppelklick für den Detail-Editor – ohne Modus und
ohne Checkboxen. Der Change ist als Phase-H-Punkt 37 in `todos.md` vorgesehen;
`todo_2.md` bleibt unverändert.

## What Changes

- **Kein Auswahl-Modus, keine Checkboxen:** Der AppBar-Umschalter
  „Auswahl-Modus“, `select_mode`, `Strg+Shift+A` und die Checkboxen an Kacheln
  und Zeilen entfallen. Ausgewählte Kacheln/Zeilen werden ausschließlich durch
  eine Umrandung gekennzeichnet.
- **Gestendirekte Auswahl:** Einfachklick wählt nur das angeklickte Buch aus und
  setzt den Anker; `Strg+Klick` schaltet das Buch in der Auswahl um und setzt den
  Anker; `Shift+Klick` wählt den Bereich vom Anker bis zum angeklickten Buch in
  der aktuell sichtbaren Reihenfolge und ersetzt die bisherige Auswahl (fehlt
  der Anker im sichtbaren Bestand, wird nur das angeklickte Buch gewählt).
- **Doppelklick öffnet Detail-Editor:** Zwei schnelle Primärklicks auf dasselbe
  Buch öffnen den Detail-Editor; der erste Klick darf das Buch dabei sofort
  auswählen. Der Einzelklick wird nicht verzögert.
- **Auswahl-Leiste unter der Toolbar:** Die Filter-Toolbar bleibt immer sichtbar.
  Sobald mindestens ein Buch ausgewählt ist, erscheint zusätzlich darunter die
  Auswahl-Leiste (Anzahl, Exportieren, Bearbeiten, Löschen, Alle sichtbaren,
  Aufheben) und verschwindet bei leerer Auswahl.
- **Bestehende Auswahl-Semantik bleibt:** Auswahl bleibt über Suche, Filter und
  Ansichtswechsel erhalten; „Alle sichtbaren“ bezieht sich auf die aktuell
  angezeigten Bücher; Rechtsklick verändert die Auswahl nie und löst seinen
  Scope (Buch ∈ Auswahl → gesamte Auswahl, sonst Einzelbuch) weiterhin erst beim
  Menüklick aus. Auswahländerungen aktualisieren nur betroffene Kacheln/Zeilen
  und die Auswahl-Leiste, ohne Neuaufbau, Flackern oder Umsortierung.
- **Tastenkürzel angepasst:** `Strg+A` wählt direkt alle sichtbaren Bücher aus,
  `Esc` hebt die Auswahl auf; `Strg+Shift+A` hat keine Funktion mehr. Tooltips,
  Hilfe-Dialog und README nennen die neuen Kürzel.

**Out of scope:** Neue Kontextmenü-Aktionen, Sammlungen (Todo 31), Reader/-
Seitenblättern (Todo 32), Änderungen an Massen-Export, Gruppen-Edit, Löschen-
Rückfrage oder Papierkorb, DB-Schema, EPUB-Dateien, Backup-Format oder
Tastenkürzel außerhalb der Bibliotheksauswahl.

## Capabilities

### New Capabilities

<!-- Keine neuen Fähigkeiten; die Auswahl bleibt Teil von ui-library. -->

### Modified Capabilities

- `ui-library`: Mehrfachauswahl ohne Modus/Checkboxen mit Umrandung,
  Mausgesten (Einfach-, Strg-, Shift-Klick), Doppelklick für den Detail-Editor
  und Auswahl-Leiste dauerhaft unter der sichtbaren Filter-Toolbar.
- `keyboard-shortcuts`: `Strg+A` wählt ohne Modus direkt alle sichtbaren Bücher
  aus, `Esc` leert die Auswahl, `Strg+Shift+A` entfällt; Hilfe/Kontextschutz
  nennen die aktuelle Auswahlbedeutung.

## Impact

- `epuby/ui/components/books.py`: Checkbox-Felder und Modus-Schalter entfernen;
  `BookItem` liefert stattdessen gezielte Umrandungs-Updates für `Card.shape`
  bzw. `ListTile.shape`; Primärgeste wird an die Bibliothekslogik delegiert.
- `epuby/ui/components/context_menu.py`: Primär-/Sekundärtrennung bleibt; der
  Primärtap reicht die Geste an die Auswahlauflösung weiter, Rechtsklick bleibt
  auswahlneutral.
- `epuby/ui/views/library.py`: `select_mode`/`toggle_select_mode` und
  `select_btn` entfallen; Anker, Gestenauflösung, Doppelklick-Erkennung,
  Auswahl-Leiste unter der Toolbar und gezielte Updates werden integriert.
- `epuby/ui/selection.py` (neu, ohne Flet-Abhängigkeit): reine Auswahl-,
  Anker-, Modifier- und Doppelklick-Zustandslogik für die UI.
- `epuby/ui/components/modifiers.py` (neu): schlanker `KeyboardListener`-
  Begleiter für Strg/Shift-Status in der Bibliothek, ohne die übrige Ansicht
  oder den Reader zu wrappen.
- `epuby/ui/app.py`: `select_btn` aus der AppBar entfernen, Modifier-Begleiter
  und Fokus-/Reset-Lebenszyklus der Bibliothek anbinden.
- `epuby/ui/shortcuts.py` und `epuby/ui/components/shortcuts.py`: Keymap und
  Hilfe auf `Strg+A`/`Esc` ohne `Strg+Shift+A` umstellen.
- Tests: `tests/test_selection.py` (neu) für Gesten-/Anker-/Doppelklicklogik;
  `tests/test_ui_smoke.py` und `tests/test_shortcuts.py` auf die neue
  Oberfläche und Kürzel umstellen.
- Dokumentation: `README.md` (Beschreibung, Kürzeltabelle, manuelle
  GUI-Prüfpunkte), `KONZEPT.md` (Entscheidung und Umsetzungsstand) und
  `todos.md` (Punkt 37 abhaken); `todo_2.md` bleibt unverändert.
- Keine neuen Abhängigkeiten, keine Daten- oder Schema-Migration.
