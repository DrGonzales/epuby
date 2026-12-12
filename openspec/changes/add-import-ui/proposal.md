# Proposal: add-import-ui

## Why

EPUBs kommen bisher nur über das CLI (`epuby-import`) oder manuelles Kopieren ins
Archiv (todos.md 14). Für die Desktop-App fehlt der direkte Weg: Ordner wählen,
importieren, Dubletten sicher erkennen – ohne Terminal und ohne doppelte Dateien.

## What Changes

- **Import-Aktion in der UI:** Button „Importieren …“ in der Bibliotheks-Toolbar
  bzw. AppBar; Ordnerauswahl über den nativen Verzeichnis-Dialog.
- **Core-Import:** EPUBs im gewählten Ordner (oberste Ebene) einlesen, Metadaten
  lesen, Zielname „Titel - Autor.epub“ mit Kollisionsnummerierung; **kopieren,
  nie verschieben** (Quelle bleibt unangetastet).
- **Duplikatprüfung per SHA-256:** inhaltlich identische Dateien werden
  übersprungen (gegen DB/Archiv und innerhalb desselben Import-Laufs); es wird
  nur ein Hinweis angezeigt, nichts importiert.
- **Ergebnis-Rückmeldung:** Fortschritt in der Statuszeile, Snack mit
  „N importiert, M Dubletten übersprungen, K fehlerhaft“; danach Refresh von
  Liste und Filterwerten.
- **Out-of-Scope:** Drag & Drop, rekursives Scannen von Unterordnern,
  Ordner-Watcher/Automatik, Rückschreiben von Metadaten ins EPUB, Umbau des
  bestehenden CLI (`import_epubs.py` bleibt unverändert nutzbar),
  Sprachcode-Normalisierung (todos.md 15, bewusst nicht Teil dieses Changes).
- **Scope:** ausschließlich todos.md 14 (Import-UI).

## Capabilities

### New Capabilities

- `import`: Ordnerbasierter EPUB-Import mit Namensschema, SHA-256-Dublettenprüfung,
  Ergebnisbericht und UI-Anbindung.

### Modified Capabilities

- (keine)

## Impact

- `epuby/core/library.py`: Import-Funktionen (Datei-Kopien, Dubletten, Bericht),
  thread-tauglich getrennt von DB-Zugriffen.
- `epuby/db/repository.py`: Hashes für die Dublettenprüfung lesen (keine
  Schema-Änderung).
- `epuby/ui/views/library.py`/`app.py`: Import-Aktion, Verzeichnis-Dialog,
  Worker-Thread, Status/Snack und Refresh.
- `tests/`: Core-Import (Kopieren, Kollision, Dublette im Bestand und im Batch,
  Fehlerfall) und UI-Verdrahtung (Stub-Page/FilePicker).
