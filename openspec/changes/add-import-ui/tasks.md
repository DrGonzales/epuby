# Tasks: add-import-ui

## 1. Core-Import (worker-tauglich)

- [x] 1.1 `Repository.file_hashes()` ergänzen (alle nicht-leeren `file_hash`) und per Test abdecken; `.venv/bin/python -m unittest discover -s tests`
- [x] 1.2 `Library.import_books(source_dir, known_hashes)` implementieren: oberste Ebene scannen, Metadaten lesen, SHA-256 gegen Bestand + Batch, `copy2` mit `build_filename`/`_unique_path`, Ergebnis-Dict (importiert/Dubletten/fehlerhaft); Quelle bleibt unverändert
- [x] 1.3 Tests für Import (drei Bücher, Quelle unverändert), Namenskollision, Dublette im Bestand, Dublette im Batch, defektes EPUB (Teilausfall), leerer Ordner; danach `ruff check .` + `ruff format --check .` + Testlauf

## 2. UI-Anbindung

- [x] 2.1 AppBar-Aktion „Importieren …“ mit `get_directory_path` (Start: `~/epuby/import`, falls vorhanden), Statuszeile „Importiere …“, Datei-I/O via `asyncio.to_thread`, danach `sync()` + `refresh_filters()`/`refresh()` und Ergebnis-Snack; manuell per Code-Review + Import-Smoke prüfen
- [x] 2.2 Headless-Tests: Import-Button öffnet Picker, Auswahl startet Import und setzt Zeitstempel/Snack, Abbruch ändert nichts, Fehler werden gemeldet; danach ruff + Testlauf
- [x] 2.3 README um Import-Feature und manuellen Prüfpunkt ergänzen (Ordner wählen → Bücher erscheinen, Quelle unverändert, Dublette wird übersprungen) und Text gegen die Implementierung prüfen

## 3. Abschluss

- [ ] 3.1 Gesamtlauf: alle Tests + `ruff check .` + `ruff format --check .` + `pip check`; GUI-Checklist um Import erweitern und gegen die UI-Flows prüfen
- [ ] 3.2 Doku: todos.md 14 abhaken, KONZEPT.md §9 (Import-UI, Teststand) aktualisieren und README-Features prüfen

## Workflow follow-up

- `openspec validate add-import-ui --strict` ausführen, Change archivieren und `openspec validate --all --strict` prüfen.
