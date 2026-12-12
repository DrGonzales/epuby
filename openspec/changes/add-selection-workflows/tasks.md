# Tasks: add-selection-workflows

## 1. DB: Export-Zeitstempel + Migration (Core)

- [x] 1.1 `schema.sql`: Spalte `last_exported_at TEXT` ergänzen; `Repository.__init__`: idempotente ALTER-Migration per `PRAGMA table_info(books)`; `WRITABLE` erweitern
- [x] 1.2 `Repository.mark_exported(book_ids)` setzt `datetime('now')`; `Book.last_exported` Feld + `_to_book`-Mapping
- [x] 1.3 `Library.export()` setzt Zeitstempel nach erfolgreichem Kopieren
- [x] 1.4 Tests: Migration auf Alt-Schema-DB (ohne Spalte), mark_exported, export setzt Zeitstempel; `.venv/bin/python -m unittest discover -s tests` + `ruff check .` + `ruff format --check .`

## 2. Massen-Operationen (Core)

- [x] 2.1 `Library.export_many(books, target_dir)`: Kopien mit `suggested_filename()` + `_unique_path()`, Fehler pro Buch abfangen, Zeitstempel nur bei Erfolg, Ergebnis-Dict (exportiert/fehlgeschlagen)
- [x] 2.2 `Library.save_edits_many(ids, series, tags)`: nur ausgefüllte Felder anwenden (Tags ersetzen), FTS sofort wirksam
- [x] 2.3 `Library.delete_many(books)`: je Buch `delete()` (Papierkorb-Nummerierung), Ergebnisliste
- [x] 2.4 Tests für alle drei Funktionen inkl. Kollisionen, Teilausfall, leere Felder; Tests + ruff

## 3. Auswahl-Infrastruktur (UI)

- [x] 3.1 `LibraryView.state`: `select_mode` + `selected: set[int]`; Toolbar-Button „Auswahl“; Auswahl-Leiste (Anzahl, Exportieren, Bearbeiten, Löschen, Alle sichtbaren, Aufheben) statt Filter-Toolbar im Modus
- [x] 3.2 Checkboxen: Kachel als Overlay oben rechts (nur im Modus), Zeile als Row [Checkbox, Cover] im `leading`; Kachel-Tap im Modus toggelt statt Detail-Dialog; Auswahl-Prune bei Refresh
- [x] 3.3 Headless-Tests (Stub-Page): Modus-Toggle, Auswahl bleibt über Filter/Ansichtswechsel, Aufheben, Prune; Tests + ruff

## 4. Massen-Export + Export-Vermerk (UI)

- [x] 4.1 API-Spike: `ft.ContextMenu` (secondary_items/trigger) und `FilePicker.get_directory_path()` an installierter Flet 1.1.4 verifizieren (Minimalbeispiel headless/importierbar); Fallback bei Problemen: GestureDetector.on_secondary_tap + PopupMenuButton
- [x] 4.2 Massen-Export: Ordner-Dialog → `export_many` via `asyncio.to_thread`, Fortschrittstext in Statuszeile, Ergebnis-Snack („N exportiert, M fehlgeschlagen: …“)
- [x] 4.3 Detailansicht: `info_row("Zuletzt exportiert", …)` („–“ wenn nie exportiert); Einzel-Export aktualisiert Anzeige nach Rückkehr
- [x] 4.4 Headless-Tests für Detail-Vermerk + Export-Flow-Verdrahtung; Tests + ruff

## 5. Gruppen-Edit + Mehrfach-Löschen (UI)

- [x] 5.1 Gruppen-Edit-Dialog (Serie, Tags; Vorbefüllung nur bei einheitlichem Wert) → `save_edits_many`, danach `on_changed()` + Snack
- [x] 5.2 Mehrfach-Löschen: eine Rückfrage mit Anzahl → `delete_many`, beide Dialoge poppen, `on_changed()` + Snack
- [x] 5.3 Headless-Tests (Dialog-Konstruktion, Callback-Verdrahtung); Tests + ruff

## 6. Kontextmenü + Internet-Suche (UI)

- [x] 6.1 `epuby/ui/components/context_menu.py`: `ft.ContextMenu`-Wrapper für Kachel/Zeile; Items Exportieren…, Löschen…, Serie/Tags bearbeiten…, Internet-Suche (Einträge Titel/Autor; `PopupMenuItem` hat kein Untermenü); Scope-Regel: Buch ∈ Auswahl → Auswahl-Aktion, sonst Einzelaktion
- [x] 6.2 Internet-Suche: `webbrowser.open` mit Google-Query (Titel bzw. Autor, URL-quotiert)
- [x] 6.3 Einzel-Export/Löschen/Edit aus dem Menü nutzen die bestehenden Flows (detail/export_book/delete-Rückfrage)
- [x] 6.4 Headless-Tests (Menü-Konstruktion, Scope-Logik, Such-URL); Tests + ruff

## 7. Abschluss

- [ ] 7.1 Gesamtlauf: alle Tests + `ruff check .` + `ruff format --check .` + `pip check`; manuelle GUI-Checkliste für den Nutzer dokumentieren (Auswahl, Export, Menü, Löschen)
- [ ] 7.2 Doku: todos.md 10–13 abhaken, KONZEPT.md §9 (M3 fertig, Phase-C-Stand), README-Features ergänzen
- [ ] 7.3 `openspec validate add-selection-workflows --strict` + `openspec archive add-selection-workflows` (Specs mergen), danach `openspec validate --all`
