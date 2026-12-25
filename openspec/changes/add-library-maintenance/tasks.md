# Tasks

## 1. Gemeinsame Ablage-Helfer

- [x] 1.1 `epuby/core/storage.py` mit `reader_cache_key(epub_path, size=None, mtime=None)`, `cover_rel_path(file_hash, ext)` und `unique_path(target)` anlegen; Formel exakt aus `EpubReader` übernehmen. Neue Tests in `tests/test_storage.py` decken Schlüssel (Default/Override, Sonderzeichen/Kürzung), Cover-Pfad und Kollisionsnummerierung ab; `.venv/bin/python -m unittest tests.test_storage -v` grün.
- [x] 1.2 `epuby/core/reader.py` auf `reader_cache_key` und `epuby/core/library.py` auf `cover_rel_path`/`unique_path` umstellen (`_unique_path` als Alias erhalten). Verifiziert durch bestehende Reader-/Import-/Export-/Delete-Tests (`tests/test_ui_smoke.py`, `tests/test_epuby.py`), `.venv/bin/python -m unittest discover -s tests` und `.venv/bin/ruff check . && .venv/bin/ruff format --check .` sauber.

## 2. Prävention bei Löschen und Sync

- [x] 2.1 `Library.delete()` um Cache-Bereinigung erweitern: vorherige DB-Zeile lesen, Reader-Cache über alten Schlüssel entfernen, Cover nur entfernen, wenn nach DB-Löschung kein Eintrag mehr darauf verweist; Fehler nur loggen. Tests in `tests/test_epuby.py` für verwaistes Cover + Reader-Cache, gemeinsam referenziertes Cover, Fehlertoleranz und unberührten Papierkorb ergänzen; `.venv/bin/python -m unittest tests.test_epuby -v` grün.
- [x] 2.2 `Library.sync()` erweitern: fehlendes Cover unveränderter Bücher neu extrahieren, bei ersetzten/entfernten Büchern altes unreferenziertes Cover und alten Reader-Cache entfernen; Papierkorb bleibt unberührt. Tests in `tests/test_epuby.py` für Ersetzen, Entfernen, unverändertes Buch mit fehlendem Cover und Papierkorb ergänzen (mit `make_epub`); `.venv/bin/python -m unittest tests.test_epuby -v` grün.
- [x] 2.3 Gesamtlauf `.venv/bin/python -m unittest discover -s tests`, `.venv/bin/ruff check .` und `.venv/bin/ruff format --check .` sauber.

## 3. Framework-freier Wartungskern

- [x] 3.1 `epuby/core/maintenance.py` mit reinem, schreibfreiem `scan_maintenance(archive_dir, data_dir, books)` und Datentypen anlegen: verwaiste Cover, veraltete Reader-Caches, fehlende Cover, Papierkorb-Dateien (Anzahl/Bytes/EPUBs), DB-/Archiv-Drift (fehlende Archivdatei, unindiziert, nicht indexierbar per `read_metadata`) inkl. Größen, sicherem Traversieren ohne Symlink-Folgen und deterministischer Sortierung. Tests in `tests/test_maintenance.py` für alle Kategorien, Größen, leere Bibliothek und Symlink-Schutz (Windows überspringen, falls `os.symlink` nicht erlaubt); `.venv/bin/python -m unittest tests.test_maintenance -v` grün.
- [x] 3.2 Wartungsaktionen implementieren: Cover-Waisen entfernen, veraltete Reader-Caches entfernen, fehlende Cover neu erzeugen (Fehler je Eintrag), Papierkorb nur auf Auswahl leeren (`.trash/` bleibt, Symlinks unberührt), nicht indexierbare EPUBs kollisionssicher in `.trash/` verschieben und DB-Eintrag entfernen (nie direkt löschen), Abgleich über `Library.sync()`, Orchestrierung `run_maintenance(...)` mit `MaintenanceOptions` (Defaults: Cover/Cache/Reparatur/Sync an, Papierkorb/Defekte aus), `MaintenanceResult` mit Bytes/Fehlern und `library_changed`; frische Worker-Verbindung verwenden. Tests für jede Aktion, Kollision, Fehlertoleranz, Idempotenz, Standardlauf und Reihenfolge; `.venv/bin/python -m unittest tests.test_maintenance -v` grün.
- [x] 3.3 Gesamtlauf `.venv/bin/python -m unittest discover -s tests`, `.venv/bin/ruff check .` und `.venv/bin/ruff format --check .` sauber.

## 4. Wartungsdialog und App-Integration

- [x] 4.1 `epuby/ui/components/maintenance.py` bauen: modaler `AlertDialog` „Wartung …“ mit Ladezustand beim Scan, Vorschau-Zeilen je Kategorie (Checkbox, Anzahl/Größe, Details bei Drift/Defekten), Standardauswahl laut Spec, deaktivierter Aktion ohne Einträge, zusätzlichem Bestätigungsdialog für Papierkorb/Defekte, gesperrten Aktionen und `esc=False` während des Laufs sowie Ergebnisbericht mit Fehlern. Headless-testbare Builder/Fakes für Vorschau, Standardoptionen, Zusatzbestätigung, Ergebnis und Fehler; Tests in `tests/test_ui_smoke.py` ergänzen; `.venv/bin/python -m unittest tests.test_ui_smoke -v` grün.
- [x] 4.2 App-Anbindung: Wartungsbutton in der AppBar (`epuby/ui/app.py`), Öffnen mit DB-Snapshot im UI-Thread und Scan/Lauf per `asyncio.to_thread`, Bibliotheks-Refresh nach `library_changed`; leichtes Betriebs-Flag in `AppContext` für Import, Backup/Restore und Wartung einführen, Wartung bei laufender anderer Operation ablehnen und Doppelstart blockieren. Tests für Betriebs-Flag/Guard und Import-Smoke des neuen Moduls ergänzen; `.venv/bin/python -m unittest tests.test_ui_smoke tests.test_shortcuts -v`, `.venv/bin/ruff check .` und `.venv/bin/ruff format --check .` sauber.
- [x] 4.3 Gesamtlauf `.venv/bin/python -m unittest discover -s tests`, `.venv/bin/ruff check .` und `.venv/bin/ruff format --check .` sauber.

## 5. Dokumentation und Abschluss

- [x] 5.1 `README.md` um den Wartungsdialog (AppBar, Kategorien, Standardauswahl, Zusatzbestätigung, Papierkorb-Warnung, Bericht) und einen manuellen GUI-Prüfpunkt ergänzen; Sichtprüfung der Abschnitte und `.venv/bin/ruff format --check .` sauber.
- [x] 5.2 `KONZEPT.md` (Umsetzungsstand, Entscheidung zu Wartung/Dateileichen, OpenSpec-Historie) und `todos.md` (Todo 25 abhaken mit Change-Verweis) fortschreiben; Sichtprüfung per `git diff` und sicherstellen, dass keine persönlichen Daten committet werden.
- [x] 5.3 Abschlussprüfung: `.venv/bin/python -m unittest discover -s tests`, `.venv/bin/ruff check .`, `.venv/bin/ruff format --check .` und `openspec validate add-library-maintenance --strict` sauber.

## Workflow follow-up

- Review durch den Nutzer; danach Change per Apply-Workflow umsetzen und in Conventional Commits pro Task-Gruppe committen.
- Nach grüner Validierung Change archivieren und Deltas in die Baseline-Specs mergen.
