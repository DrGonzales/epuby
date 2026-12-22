# Proposal

## Why

Der Zuordnungsdialog „Zu Sammlung hinzufügen …“ setzt voraus, dass bereits eine
Sammlung existiert. Wer beim Zuordnen merkt, dass die passende Sammlung fehlt,
muss den Dialog schließen und über „Sammlungen verwalten …“ neu starten. Mit dem
vorhandenen Bestand von rund 1.000 Büchern fällt außerdem auf, dass Such- und
Filterwechsel sowie Sammelaktionen träge wirken: Die Bibliothek baut bei jedem
Refresh alle Kacheln und Kontextmenüs neu auf und lädt für das Auswahl-Pruning
zusätzlich alle Bücher.

## What Changes

- **Direktanlage im Zuordnungsdialog:** Der Rechtsklick-Dialog erhält ein Feld
  „Neue Sammlung“ mit „Anlegen & hinzufügen“. Eine neue Sammlung wird validiert,
  angelegt und die betroffenen Bücher sofort zugeordnet; Fehler erscheinen
  inline, die Liste aktualisiert sich ohne erneutes Öffnen.
- **Wiederverwendung der Kacheln:** Unveränderte Bücher behalten beim Refresh
  ihre Kachel und ihr Kontextmenü. Nur neue oder inhaltlich geänderte Bücher
  werden neu aufgebaut; die Auswahlumrandung wird weiterhin gezielt gesetzt.
- **Gebündelte Auswahlupdates:** Ändern sich mehrere Kacheln gleichzeitig (z. B.
  „Alle sichtbaren“), wird das Raster einmal statt pro Kachel aktualisiert.
- **Pruning ohne Volltabellen-Scan:** Beim Refresh werden nur noch die
  ausgewählten bzw. verankerten IDs in der DB geprüft, nicht alle Bücher geladen.

**Out of scope:** Pagination/Virtualisierung des Rasters, Änderungen am
Datenmodell oder an EPUB-Dateien, neue Sammlungsfunktionen wie Verschachtelung
oder Sortierung innerhalb einer Sammlung.

## Capabilities

### Modified Capabilities

- `collections`: Sammlungen lassen sich direkt im Zuordnungsdialog anlegen und
  werden dabei sofort den betroffenen Büchern zugeordnet.
- `ui-library`: Die Bibliotheksansicht bleibt auch bei rund 1.000 Büchern bei
  Suche, Filterwechsel und Sammelauswahl reaktionsschnell.

## Impact

- `epuby/ui/components/collections.py`: Anlageformular im Zuordnungsdialog.
- `epuby/ui/views/library.py`: Kachel-/Menü-Cache, gebündelte Auswahlupdates,
  Pruning über ausgewählte IDs.
- `epuby/ui/app.py`: Cache bei Wiederherstellung leeren.
- `epuby/db/repository.py`: `existing_book_ids` für gezieltes Pruning.
- Tests: `tests/test_epuby.py`, `tests/test_ui_smoke.py`.
- Dokumentation: `README.md`, `KONZEPT.md`; `todo_2.md` bleibt unverändert.
- Keine neuen Abhängigkeiten, kein Schema- oder Backup-Format-Wechsel.
