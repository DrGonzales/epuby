# Proposal

## Why

Autor:innen sind in Bestandsdaten uneinheitlich geschrieben (z. B. „Fanu, Sheridan le“
neben „Sheridan le Fanu“ oder abweichende Groß-/Kleinschreibung). Diese Varianten
erscheinen im Autorfilter getrennt, und es gibt bisher keinen Weg, sie kontrolliert
zusammenzuführen; auch im Gruppen-Edit lassen sich nur Serie und Tags pflegen, nicht
die Autor:innen selbst. Die beiden offenen Punkte aus Phase G (Todos 29 und 30)
schließen diese Lücken, ohne Metadaten ins EPUB zurückzuschreiben.

## What Changes

- **Autor:innen-Namen vereinheitlichen (Todo 29):** Neuer Dialog aus der
  Bibliotheks-Toolbar. Er bietet die vorhandenen Autor:innen zur Auswahl, erkennt
  Varianten/Schreibweisen desselben Namens im Bestand und schlägt zusätzlich die
  Umwandlung zwischen „Vorname Nachname“ und „Nachname, Vorname“ vor. Eine Vorschau
  listet die betroffenen Buchtitel; erst nach ausdrücklicher Bestätigung werden alle
  Vorkommen des gewählten Namens in der DB umbenannt (inkl. `author_sort`, ohne
  Dubletten in einer Autorenliste). Die EPUB-Dateien bleiben unverändert.
- **Autor:innen im Gruppen-Metadaten-Edit (Todo 30):** Der bisherige Dialog
  „Serie/Tags bearbeiten“ wird zu „Metadaten bearbeiten“ und bekommt ein Feld
  „Autor:innen, mit Semikolon getrennt“. Standard ist das Hinzufügen fehlender Namen
  (idempotent, ohne Dubletten); bestehende Autor:innen zu ersetzen ist nur über eine
  ausdrückliche Option mit Warnung und Bestätigung möglich. Leere Eingaben ändern
  nichts, `author_sort` wird konsistent mitgeführt, FTS und Filter aktualisieren sich.
- **Gemeinsame Autor:innen-Logik:** Parsen/Formatieren (Semikolon-Semantik),
  Varianten-Erkennung und Namensumwandlung landen framework-frei in
  `epuby/core/authors.py`; Detail-Editor und Gruppen-Edit nutzen dieselben Regeln.
- **Spezifikationskorrektur:** Die bestehende metadata-edit-Anforderung nennt bei
  Autor:innen noch „kommagetrennt“; sie wird an die seit Todo 20 geltende
  Semikolon-Trennung angepasst.

Out of scope: Freitext-Suchen/Ersetzen über beliebige Namensteile, das gleichzeitige
Zusammenführen aller erkannten Varianten in einem Schritt, Änderungen an EPUB-Dateien,
neue Tastenkürzel, Sammlungen (Todo 31), Seitenblättern (Todo 32) sowie eine
DB-Schema-Migration.

## Capabilities

### New Capabilities

- `author-management`: Dialoggestützte Vereinheitlichung von Autor:innen-Namen mit
  Varianten-/Umwandlungsvorschlägen, Vorschau, Bestätigung und konsistenter
  DB-Umbenennung.

### Modified Capabilities

- `metadata-edit`: Gruppen-Edit umfasst zusätzlich Autor:innen mit
  Hinzufügen-Standard, ausdrücklichem Ersetzen samt Warnung/Bestätigung und
  `author_sort`-Pflege; Detail-Editor-Beschreibung nutzt die gültige
  Semikolon-Trennung.

## Impact

- Neue Module: `epuby/core/authors.py` (framework-freie Autor:innen-Logik) und
  `epuby/ui/components/author_rename.py` (Umbenennen-Dialog).
- `epuby/db/repository.py`: atomare Umbenennung aller betroffenen Bücher.
- `epuby/core/library.py`: `rename_author`, erweitertes `save_edits_many`
  (Autor:innen hinzufügen/ersetzen, `author_sort`-Pflege, tatsächlich geänderte
  Bücher zählen).
- `epuby/ui/views/library.py`: Toolbar-Einstieg, Gruppen-Edit-Feld, Option/Warnung/
  Bestätigung für Ersetzen, Refresh von Filtern und aktivem Autorfilter.
- `epuby/ui/components/context_menu.py`: Menüeintrag „Metadaten bearbeiten …“.
- `epuby/ui/views/detail.py`: nutzt die gemeinsamen Parse-/Format-Helfer unverändert
  weiter (bestehende Importpfade bleiben erhalten).
- Tests: neu `tests/test_authors.py`; Erweiterungen in `tests/test_epuby.py` und
  `tests/test_ui_smoke.py`.
- Dokumentation: `todos.md` (29, 30), `KONZEPT.md` (§9/§11, offene
  Datenqualität), README-Beschreibung der Verwaltungsfunktionen.
- Keine Änderung an Abhängigkeiten, DB-Schema, Import, Export oder Backup-Format;
  Sicherungen enthalten die umbenannten Metadaten automatisch über die DB.
