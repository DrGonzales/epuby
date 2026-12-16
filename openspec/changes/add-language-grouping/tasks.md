# Tasks

## 1. Kanonischer Sprach-Mapper

- [x] 1.1 `epuby/core/languages.py` mit `canonical_language(raw)` anlegen: trimmen, Primärtag (`-`, `_`, `/`), 2-Buchstaben groß, ISO-639-2-Tabelle (B und T) auf 639-1, unbekannt groß, leer leer; Verify: `python -c "from epuby.core.languages import canonical_language as c; print([c(v) for v in ['de','de-DE','deu','ger','DE','en-US','xyz','']])"` liefert `['DE','DE','DE','DE','DE','EN','XYZ','']`
- [x] 1.2 Unit-Tests `tests/test_languages.py` für Mapping-Tabelle, Groß-/Kleinschreibung, Subtags, unbekannte und leere Codes; Verify: `.venv/bin/python -m unittest tests.test_languages` grün, danach `ruff check .` + `ruff format --check .`

## 2. Repository: Zähler und Filter auf Gruppen

- [x] 2.1 In `Repository.__init__` die deterministische SQL-Funktion `language_code` registrieren; `_where` auf `language_code(b.language) = ?` umstellen (Filterwert vorher mit `canonical_language` normalisieren) und `language_counts` über `language_code(b.language)` gruppieren; Verify: bestehende Sprachfilter-Tests laufen (erwartete Schlüssel werden kanonisch) und `list_books(language="DE")` findet Rohwert `deu`
- [x] 2.2 Tests ergänzen: Aggregation `de`/`de-DE`/`deu`/`ger` → `DE (n)` inkl. Suche/Autor-Scope, Filter mit kanonischem und rohem Eingabewert, leere/Whitespace-Sprache erzeugt keine Option; bestehende Erwartungen in `tests/test_epuby.py` auf `DE`/`EN` anpassen; Verify: `.venv/bin/python -m unittest discover -s tests` grün, danach ruff

## 3. UI und Dokumentation

- [ ] 3.1 UI-Test in `tests/test_ui_smoke.py`: `LibraryView`-Dropdown zeigt bei gemischten Rohwerten genau eine Option „DE (n)“ (Stub-Page), Auswahl setzt den Filter kanonisch; Verify: Test grün, danach ruff
- [ ] 3.2 Doku: `todos.md` 15 auf `[x]` mit Zusammenfassung, `KONZEPT.md` §9 (Absatz Sprachgruppierung) sowie M4-/§11-Zeile auf erledigt; Verify: keine veralteten „Normalisierung beim Import“-Aussagen, danach `unittest` + ruff

## 4. Abschlussprüfung

- [ ] 4.1 Gesamtlauf `.venv/bin/python -m unittest discover -s tests` + ruff; die drei Szenarien aus `specs/search-filter/spec.md` (eine Option, Filter trifft alle Varianten, unbekannter Code groß) stichprobenartig über Repository und Dropdown prüfen

## Workflow follow-up

- Change nach Review archivieren (`openspec archive add-language-grouping`) und Deltas in die Baseline mergen.
