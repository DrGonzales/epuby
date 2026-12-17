# Proposal

## Why

Reader und Bibliothek lassen sich bisher fast ausschließlich per Maus bedienen.
Gerade beim Lesen (Kapitel blättern, Zen, Schriftgröße, Farbschema) und bei der
täglichen Verwaltung (Suche, Import, Auswahl, Export, Löschen, Ansichtswechsel)
fehlen Tastenkürzel. Sie machen die App schneller bedienbar und sind ein
expliziter Roadmap-Punkt (Todo 28).

## What Changes

- **Reader:** Tastenkürzel für Kapitelwechsel, Zen/Esc, Schriftgröße,
  Lesebreite, Farbschema und Temperatur; natives Scrollen bleibt unberührt.
- **Bibliothek/Verwaltung:** Tastenkürzel für Suche, Import, Auswahl-Modus,
  Alle-auswählen, Aufheben, Export der Auswahl, Löschen mit Rückfrage, Detail
  bei genau einem ausgewählten Buch und Ansichtswechsel.
- **Detail-Dialog:** `Strg+S` speichert die Metadaten wie der „Speichern“-Button
  (nur bei offenem Detail-Dialog; nicht bei darüberliegender Rückfrage).
- **Kontextschutz:** Kürzel lösen nicht aus, solange ein modaler Dialog offen
  ist; ausgenommen sind dialogeigene Kürzel wie `Strg+S` im Detail-Dialog.
  Bei fokussiertem Suchfeld bleibt die Texteingabe unangetastet (außer
  `Strg+F`). Snackbars blockieren keine Kürzel; Aktionen mit fehlender
  Vorbedingung (leere Auswahl, erstes/letztes Kapitel) sind No-ops.
- **Auffindbarkeit:** F1 öffnet einen Dialog „Tastenkürzel“ mit allen Kürzeln;
  ein Tastatur-Button in der AppBar (Tooltip „Tastenkürzel (F1)“) öffnet ihn
  ebenfalls. Tooltips der betroffenen Schaltflächen nennen ihre Kürzel.
- Headless-Tests für Key-Matching, Kontextschutz, Hilfe-Dialog und die
  Handler; manueller GUI-Prüfpunkt in README.

Out of scope: konfigurierbare/umbelegbare Shortcuts, globale OS-Hotkeys,
Shortcuts für Filter-Dropdowns, Backup/Restore/Theme/About und der optionale
Bibliotheks-Zen-Modus (Todo 18b). Die vollständige Inventur und Begründung
stehen in `design.md`.

## Capabilities

### New Capabilities

- `keyboard-shortcuts`: Kontextabhängige Tastenkürzel für Reader und
  Bibliothek/Verwaltung inklusive Kontextschutz und F1-Hilfe.

### Modified Capabilities

- (keine)

## Impact

- Neue Module `epuby/ui/shortcuts.py` (Matching, Keymaps, Kontextschutz) und
  `epuby/ui/components/shortcuts.py` (Hilfe-Dialog).
- `epuby/ui/views/library.py` und `epuby/ui/views/reader.py`: Handler,
  Fokus-Tracking, Hilfsmethoden, Tooltips.
- `epuby/ui/app.py`: AppBar-Button für Tastenkürzel, Handler-Installation.
- Tests: `tests/test_shortcuts.py` (neu), Erweiterungen in
  `tests/test_ui_smoke.py`.
- Dokumentation: README (Tastenkürzel + manueller GUI-Prüfpunkt),
  `todos.md` 28, `KONZEPT.md`.
- Keine Änderungen an DB, Import/Export-Logik, Reader-Darstellung oder
  Release-Workflow.
