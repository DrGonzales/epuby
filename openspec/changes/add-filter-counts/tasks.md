# Tasks: add-filter-counts

## 1. Repository-Facetten

- [x] 1.1 WHERE-Aufbau aus `list_books()` in einen gemeinsamen Helfer ziehen (FTS inkl. LIKE-Fallback) und sicherstellen, dass die bestehenden Such-/Filter-Tests unverändert grün sind
- [x] 1.2 `author_counts(query, language)` und `language_counts(query, author)` ergänzen (Anzahl je Wert, Scope ohne eigenen Filter, `COUNT(DISTINCT id)`) sowie eine Gesamtzahl-Abfrage für „Alle“; Tests für Kombinationen, Mehrfachautoren und leere Sprache
- [x] 1.3 Tests + `ruff check .` + `ruff format --check .` + kompletter Testlauf

## 2. UI-Anbindung

- [ ] 2.1 `LibraryView.refresh_filters()` auf Zähler umstellen: Labels „Wert (n)“ und „Alle (n)“, gewählten Wert bei 0 Treffern als `Wert (0)` ergänzen und ausgewählt lassen; Filterverhalten unverändert
- [ ] 2.2 Headless-Tests: Options-Labels mit Anzahl, „Alle“-Summe, gewählter Wert bei 0 Treffern, Aktualisierung nach Edit/Import; danach ruff + Testlauf
- [ ] 2.3 README (Filter-Feature, manueller Prüfpunkt) und KONZEPT-Hinweis zu Facetten ergänzen und gegen die Implementierung prüfen

## 3. Abschluss

- [ ] 3.1 Gesamtlauf: alle Tests + `ruff check .` + `ruff format --check .` + `pip check`; GUI-Checklist um Filter-Zähler erweitern
- [ ] 3.2 Doku: todos.md 16 abhaken, KONZEPT.md §9 (Facetten-Zähler, Teststand) aktualisieren

## Workflow follow-up

- `openspec validate add-filter-counts --strict` ausführen, Change archivieren und `openspec validate --all --strict` prüfen.
