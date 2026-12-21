# Proposal

## Why

Bücher lassen sich bisher nur über Tags (Freitext-Metadaten), Serie (Verlagsfeld)
und die Metadatenfelder ordnen. Für eigene, benannte Zusammenstellungen wie
„Urlaub“, „Lesekreis“ oder „Sachbücher“, in denen ein Buch in mehreren
Sammlungen liegen kann, fehlt eine dauerhafte many-to-many-Zuordnung. Todo 31
schließt diese Lücke, ohne Tags oder Serie umzudeuten und ohne EPUB-Dateien zu
verändern.

## What Changes

- **Sammlungen als eigenes Datenmodell:** Neue Tabellen für benannte Sammlungen
  und ihre many-to-many-Zuordnung zu Büchern; Namen werden getrimmt und sind
  ohne Rücksicht auf Groß-/Kleinschreibung eindeutig. Die Bibliothek bleibt
  Quelle der Wahrheit in der DB; EPUBs bleiben unverändert.
- **Repository und Service:** Sammlungen anlegen, umbenennen, löschen sowie
  Bücher hinzufügen/entfernen; Zuordnungen sind idempotent. Beim Löschen einer
  Sammlung verschwinden nur Zuordnungen, beim Löschen eines Buchs nur dessen
  Zuordnungen (Fremdschlüssel-Cascade); Bücher, Dateien und übrige Sammlungen
  bleiben erhalten.
- **Zuordnung per Kontextmenü:** Neuer Eintrag „Zu Sammlung hinzufügen …“ im
  Rechtsklick-Menü, der für das betroffene Einzelbuch oder die gesamte Auswahl
  die vorhandenen Sammlungen mit Zuordnungsstatus zeigt und Hinzufügen bzw.
  Entfernen für alle betroffenen Bücher erlaubt. Rechtsklick und Auswahlregeln
  bleiben unverändert.
- **Verwalten, Anzeigen und Filtern:** Toolbar-Dropdown „Sammlung“ mit
  Trefferzählern („Alle (n)“, „Name (n)“), kombinierbar mit Suche, Autor- und
  Sprachfilter; Dialog „Sammlungen verwalten …“ zum Anlegen, Umbenennen und
  Löschen mit Bücheranzahl und Bestätigung; Anzeige der Sammlungen eines Buchs
  im Detail-Dialog.
- **Abgrenzung zu Tags und Serie:** Sammlungen sind explizite, benannte
  Zuordnungen und keine Metadatenfelder im EPUB; Tags und Serie bleiben in
  Inhalt, Suche und Gruppen-Edit unverändert.

**Out of scope:** Verschachtelte Sammlungen, Sortierung/Reihenfolge innerhalb
einer Sammlung, automatische/smarte Sammlungen nach Regeln, Sammlungen als
EPUB-Metadatum, Export-/Dateinamensschema nach Sammlung, eigene Sammlungs-Seite,
Mehrbenutzer-/Cloud-Synchronisation sowie Änderungen an Serien-/Tag-Logik.

## Capabilities

### New Capabilities

- `collections`: Benannte Sammlungen mit many-to-many-Zuordnung zu Büchern,
  Kontextmenü-Zuordnung für Einzelbuch und Mehrfachauswahl, Verwaltungsdialog,
  Detailanzeige sowie Lösch-/Cascade-Verhalten.

### Modified Capabilities

- `search-filter`: Filter um eine Sammlungsauswahl mit Zählern erweitern;
  kombinierbar mit Suche, Autor- und Sprachfilter.
- `ui-library`: Kontextmenü um „Zu Sammlung hinzufügen …“ ergänzen, das den
  bestehenden Auswahl-Scope (Einzelbuch oder gesamte Auswahl) respektiert.

## Impact

- `epuby/db/schema.sql`: Tabellen `collections` und `book_collections` samt
  Index und Fremdschlüssel-Cascade (idempotent über das bestehende Schema-Skript,
  keine Änderung an `books` oder am FTS5-Index).
- `epuby/db/repository.py`: CRUD/Zuordnung/Validierung sowie Filter- und
  Zählerabfragen.
- `epuby/core/library.py`: `books()` reicht den Sammlungsfilter durch.
- `epuby/ui/components/context_menu.py`: neuer Menüeintrag und Callback.
- Neu `epuby/ui/components/collections.py`: Zuordnungs- und Verwaltungsdialog.
- `epuby/ui/views/library.py`: Toolbar-Dropdown/Verwaltungsbutton, Zustand
  `collection`, Kontextmenü-Anbindung, Filter-/Zähleraktualisierung.
- `epuby/ui/views/detail.py`: schreibgeschützte Anzeige „Sammlungen“.
- Tests: `tests/test_epuby.py`, `tests/test_ui_smoke.py`,
  `tests/test_backup.py`.
- Dokumentation: `README.md`, `KONZEPT.md`, `todos.md` (Punkt 31); `todo_2.md`
  bleibt unverändert.
- Keine neuen Abhängigkeiten, kein neues Backup-Format (DB-Snapshot enthält die
  neuen Tabellen automatisch).
