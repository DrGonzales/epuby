# Tasks

## 1. Sammlung im Zuordnungsdialog anlegen

- [x] 1.1 `epuby/ui/components/collections.py` um Eingabefeld „Neue Sammlung“, Aktion „Anlegen & hinzufügen“, Inline-Fehler und dynamischen Listenaufbau erweitern; neue Sammlung sofort den Zielbüchern zuordnen und `on_changed` auslösen. Verifiziert durch Smoke-Tests für Anlegen, Trimmen, Leer-/Dublettenfehler, erste Sammlung ohne Bestand, weitere Sammlung bei geöffnetem Dialog und unveränderte EPUBs.
- [x] 1.2 Tests, Lint und Commit: `.venv/bin/python -m unittest discover -s tests`, `.venv/bin/ruff check .`, `.venv/bin/ruff format --check .`; danach `feat(ui): Sammlungen im Zuordnungsdialog anlegen`.

## 2. Bibliothek bei großem Bestand beschleunigen

- [x] 2.1 `Repository.existing_book_ids` für gezieltes Pruning ergänzen und in `LibraryView.refresh` statt des vollständigen `Library.books()`-Ladens verwenden. Verifiziert durch Repository-Test und UI-Test mit ausgewähltem/gelöschtem Buch.
- [x] 2.2 `LibraryView` um einen Kachel-/Menü-Cache mit Signaturvergleich erweitern, unveränderte Kacheln wiederverwenden, geänderte nur einzeln neu bauen und den Cache bei Löschen/Restore leeren. Verifiziert durch UI-Tests für Identität nach Refresh/Suche, Neuaufbau nur des geänderten Buchs und erhaltene Auswahl.
- [x] 2.3 `_sync_selection_ui` bei mehreren Änderungen auf ein gebündeltes Raster-Update umstellen; bestehenden Test auf das neue Verhalten anpassen. Verifiziert durch UI-Test für „Alle sichtbaren“ und Aufheben.
- [x] 2.4 Messung mit dem vorhandenen Bestand (956 Bücher) wiederholen und Ergebnis im Design/Commit dokumentieren.
- [x] 2.5 Tests, Lint und Commit: vollständiger Testlauf sowie Ruff; danach `perf(ui): Kacheln bei Filterwechsel wiederverwenden`.

## 3. Dokumentation und Abschluss

- [x] 3.1 `README.md` um Direktanlage im Zuordnungsdialog und einen manuellen Prüfpunkt für große Bestände ergänzen; `KONZEPT.md` um Cache-/Performance-Entscheidung und die Direktanlage aktualisieren.
- [x] 3.2 Gesamtprüfung und Commit: Tests, Ruff und `openspec validate --specs`; danach `docs(collections): Direktanlage und Performance dokumentieren`.

## Workflow follow-up

- Change nach Review gemäß `/openspec-archive-change` archivieren und Deltas in die Baseline-Specs übernehmen.
- Danach `openspec validate --specs` und den vollständigen Testlauf erneut prüfen; `todo_2.md` unverändert lassen.
