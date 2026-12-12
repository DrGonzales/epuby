# Proposal: add-selection-workflows

## Why

Bisher lassen sich Bücher nur einzeln exportieren, bearbeiten oder löschen – bei
einer Sammlung von hunderten EPUBs ist das mühsam (todos.md 10–13, Phase C).
Mehrfachauswahl, Kontextmenü und ein Export-Vermerk machen die Kern-Workflows
alltagstauglich und schließen den M3-Rest aus KONZEPT.md.

## What Changes

- **Mehrfachauswahl** in Raster- und Listenansicht: Auswahl-Modus mit Checkboxen,
  Auswahl-Leiste (Anzahl + Aktionen), Auswahl bleibt bei Suche/Filter-Wechsel erhalten (todo 10).
- **Massen-Export:** ausgewählte Bücher per Ordner-Dialog an ein Ziel kopieren
  (Dateiname „Titel - Autor.epub“, Kollisionsnummerierung), Fortschritt + Ergebnis-Rückmeldung (todo 10).
- **Gruppen-Metadaten-Änderung:** Serie/Tags für alle ausgewählten Bücher setzen;
  nur ausgefüllte Felder werden geändert (todo 10).
- **Kontextmenü** (Rechtsklick) auf Kachel/Zeile: Exportieren, Löschen (mit Rückfrage),
  Serie/Tags bearbeiten, Internet-Suche nach Titel/Autor; bei aktiver Auswahl wirken
  die Aktionen auf die Auswahl (todos 11+12).
- **„Zuletzt exportiert“-Vermerk:** Zeitstempel pro Buch (DB), gesetzt bei Einzel- und
  Massen-Export, sichtbar in der Detailansicht (todo 13).
- **Mehrfach-Löschen:** eine Rückfrage für N Bücher, alle in den Papierkorb (`.trash/`).

**Out of Scope:** Import-UI (todo 14), Sprach-Normalisierung (todo 15), Filter-Zähler
(todo 16), optionale Namensschema-Templates beim Export (KONZEPT A4, vertagt),
Metadaten ins EPUB zurückschreiben (Entscheidung 11.12.2026).

## Capabilities

### New Capabilities

(keine – die neuen Anforderungen gehören zu bestehenden Fähigkeiten)

### Modified Capabilities

- `export`: Mehrfach-Export (Ordner-Dialog, Kopien, Kollisionsnummerierung) kommt hinzu;
  Einzel-Export setzt zusätzlich den Export-Zeitstempel; neuer „Export-Vermerk“
  (Anzeige in der Detailansicht).
- `metadata-edit`: Gruppen-Änderung von Serie/Tags für eine Auswahl (nur ausgefüllte Felder).
- `ui-library`: Auswahl-Modus mit Checkboxen und Auswahl-Leiste; Kontextmenü mit
  Export/Löschen/Meta-Edit/Internet-Suche; Detailansicht zeigt „Zuletzt exportiert“.
- `delete-trash`: Mehrfach-Löschen mit einer gemeinsamen Rückfrage.

## Impact

- **DB:** `schema.sql` + `repository.py` – neue Spalte `last_exported_at` (TEXT),
  ALTER-Migration für bestehende DBs, `WRITABLE` erweitern, Markier-Funktion.
- **Core:** `epuby/core/library.py` – `export()` setzt Zeitstempel; neu:
  `export_many()`, `save_edits_many()`, `delete_many()` (Papierkorb-Logik wiederverwenden).
- **UI:** `epuby/ui/views/library.py` (Auswahl-Zustand, -Leiste, Modus-Button),
  `epuby/ui/components/books.py` (Checkboxen, Rechtsklick), neues Kontextmenü-Component,
  `epuby/ui/views/detail.py` (Export-Vermerk), Gruppen-Edit-Dialog.
- **Flet-API:** Rechtsklick/Menü-API der installierten Version 1.1.4 vorab prüfen (Spike).
- **Tests:** unittest für Core (Bulk-Operationen, Migration, Zeitstempel) + headless UI-Smoke.
- **Doku:** todos.md 10–13 abhaken, KONZEPT.md §9 (M3 fertig), README-Feature-Liste.
