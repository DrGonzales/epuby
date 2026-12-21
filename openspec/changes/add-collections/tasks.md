# Tasks

## 1. Datenmodell und Repository-Grundlagen

- [x] 1.1 `epuby/db/schema.sql` um `collections`, `book_collections` (zusammengesetzter Primärschlüssel, `ON DELETE CASCADE` auf beiden Fremdschlüsseln) und `idx_book_collections_collection` ergänzen; sicherstellen, dass eine bestehende DB ohne diese Tabellen beim Öffnen automatisch ergänzt wird. Verifiziert durch Unit-Test mit einer vorab angelegten Alt-DB und `.venv/bin/python -m unittest discover -s tests`.
- [x] 1.2 `epuby/db/repository.py` um `list_collections`, `collection_counts` (ohne Filter), `create_collection`, `rename_collection`, `delete_collection`, `add_books_to_collection`, `remove_books_from_collection`, `collection_book_ids` und `collections_for_book` erweitern: Trimmen, leere/doppelte Namen (Unicode-casefold) mit `ValueError`, alphabetische Sortierung, idempotentes Hinzufügen/Entfernen. Verifiziert durch Tests für Anlegen/Umbenennen/Löschen, many-to-many, Dubletten, Umlaut-Namen, Cascade beim Löschen eines Buchs (Sammlung bleibt) und beim Löschen einer Sammlung (Bücher bleiben).
- [x] 1.3 Tests, Lint und Commit: `.venv/bin/python -m unittest discover -s tests`, `.venv/bin/ruff check .` und `.venv/bin/ruff format --check .` müssen mit Exit-Code 0 laufen; danach Conventional Commit `feat(db): Sammlungen und Zuordnungen anlegen`.

## 2. Filter und Zähler im Repository

- [x] 2.1 `Repository._where`/`_query_filtered` und die Abfragen um optionalen `collection_id: int | None = None` erweitern (`IN`-Subquery auf `book_collections`); `list_books`, `count_matching`, `author_counts`, `language_counts` sowie `collection_counts(query, author, language)` mit der beschriebenen Zähler-Semantik implementieren (Sammlungszähler ohne Sammlungsfilter, Autoren-/Sprachzähler inklusive aktivem Sammlungsfilter, keine Duplikate bei Mehrfachsammlungen). Verifiziert durch Tests für Kombinationen aus Suche, Autor, Sprache und Sammlung sowie Zähler mit 0 Treffern.
- [x] 2.2 `Library.books()` in `epuby/core/library.py` um optionalen `collection_id`-Parameter erweitern und durchreichen; Tests für gefilterte Bibliotheksabfragen ergänzen. Verifiziert mit `.venv/bin/python -m unittest discover -s tests`.
- [x] 2.3 Tests, Lint und Commit: vollständiger Testlauf sowie `ruff check`/`ruff format --check` grün; danach Conventional Commit `feat(db): Sammlungsfilter und Zähler ergänzen`.

## 3. Kontextmenü, Zuordnungsdialog und Detailanzeige

- [x] 3.1 `epuby/ui/components/context_menu.py` um Callback `on_collect` und Menüeintrag „Zu Sammlung hinzufügen …“ erweitern; `LibraryView._menu_for` bindet den Eintrag mit dynamischer Scope-Auflösung über `_context_books(b)` ein. Verifiziert durch Smoke-Tests für Menüeintrag, Einzelbuch-, Mehrfachauswahl- und Nicht-Auswahl-Scope sowie unveränderte Rechtsklick-Auswahl.
- [x] 3.2 `epuby/ui/components/collections.py` mit `open_assign_collections_dialog(ctx, books, on_changed)` anlegen: Liste der Sammlungen mit Status „alle zugeordnet“/„teilweise zugeordnet“/„nicht zugeordnet“ und Buttons „Hinzufügen“/„Entfernen“ (deaktiviert bei vollständiger/leerer Zuordnung), sofortige Wirkung auf alle Zielbücher, Hinweis bei fehlenden Sammlungen, Aktualisierung von Zeile/Anzahl und `on_changed`. Verifiziert durch Smoke-Tests für Einzelbuch, Mehrfachauswahl, gemischten Status, Hinzufügen/Entfernen, leere Sammlungsliste und Schließen ohne Änderung.
- [x] 3.3 `LibraryView._assign_collections` verdrahten (Modifier-Reset beim Öffnen, `on_changed` aktualisiert Filter/Raster, `focus_modifiers` nach Schließen); `epuby/ui/views/detail.py` um schreibgeschützte Info-Zeile „Sammlungen“ (kommagetrennt oder „–“) über `collections_for_book` ergänzen. Verifiziert durch Smoke-Tests für Detailanzeige mit/ohne Zuordnung und Aktualisierung nach Zuordnung.
- [x] 3.4 `README.md` um Beschreibung und manuellen GUI-Prüfpunkt für „Zu Sammlung hinzufügen …“ (Mehrfachauswahl, gemischter Status, Detailanzeige) ergänzen; Diff prüfen.
- [x] 3.5 Tests, Lint und Commit: vollständiger Testlauf sowie `ruff check`/`ruff format --check` grün; danach Conventional Commit `feat(ui): Bücher über Kontextmenü Sammlungen zuordnen`.

## 4. Verwaltungsdialog, Toolbar-Filter und Zähler

- [x] 4.1 `open_manage_collections_dialog(ctx, on_changed)` in `epuby/ui/components/collections.py` implementieren: Anlegen per Eingabefeld/Button, Liste mit Bücheranzahl, Umbenennen-Folgedialog, Löschen mit Bestätigung (Hinweis: nur Zuordnungen, keine Bücher), Fehlermeldungen bei leerem/doppeltem Namen, Aktualisierung der Liste und `on_changed` nach Änderungen. Verifiziert durch Smoke-Tests für Anlegen, Umbenennen, Löschen bestätigt/abgebrochen, Fehlerfälle und erhaltene Bücher.
- [x] 4.2 `LibraryView` in `epuby/ui/views/library.py` erweitern: `state["collection"]`, Toolbar-Dropdown „Sammlung“ mit Optionen „Alle (n)“/„Name (n)“, IconButton „Sammlungen verwalten …“, `_shown_books` mit Sammlungsfilter, `refresh_filters` inklusive Sammlungszählern und -optionen (ungültige/entfernte Auswahl auf „Alle“ zurücksetzen), Callback für beide Dialoge, kompakte Toolbar-Breiten. Verifiziert durch Smoke-Tests für Optionen/Zähler, Kombination mit Suche/Autor/Sprache, 0-Treffer-Erhalt, Umbenennen/Löschen der aktiven Sammlung, Aktualisierung nach Zuordnung, Auswahlerhalt und Dialog öffnen.
- [x] 4.3 `README.md` um Funktionsbeschreibung Sammlungen, Filter-Zähler und GUI-Prüfpunkte für Verwalten/Filter ergänzen; Diff prüfen.
- [x] 4.4 Tests, Lint und Commit: vollständiger Testlauf sowie `ruff check`/`ruff format --check` grün; danach Conventional Commit `feat(ui): Sammlungen verwalten und filtern`.

## 5. Integration, Dokumentation und Abschluss

- [x] 5.1 Backup-/Restore-Test in `tests/test_backup.py` ergänzen: Sammlungen und Zuordnungen bleiben nach `create_backup`/`restore_backup` erhalten; alten DB-Startfall prüfen. Verifiziert mit `.venv/bin/python -m unittest discover -s tests`.
- [x] 5.2 `KONZEPT.md` um Datenmodell/Entscheidungen und umgesetzten Stand (§9, Sammlungen, Abgrenzung zu Tags/Serie) ergänzen und `todos.md` Punkt **31 · Sammlungen anlegen und zuordnen** nach erfolgreicher Umsetzung abhaken; `todo_2.md` bleibt unverändert. Verifiziert durch Diff-/Status-Prüfung.
- [x] 5.3 Gesamtprüfung und Commit: `.venv/bin/python -m unittest discover -s tests`, `.venv/bin/ruff check .`, `.venv/bin/ruff format --check .` und `openspec validate --specs` müssen grün sein; danach Conventional Commit `docs(collections): Sammlungen dokumentieren`.

## Workflow follow-up

- Nach Review und Implementierung den Change `add-collections` gemäß `/openspec-archive-change` archivieren und die Deltas in die Baseline-Specs übernehmen.
- Anschließend `openspec validate --specs` und den vollständigen Testlauf erneut prüfen; `todo_2.md` unverändert lassen.
- Manuelle GUI-Prüfung der Toolbar bei Mindestbreite 960×620 sowie der verschachtelten Dialoge (`Esc` schließt zuerst den obersten) durchführen.
