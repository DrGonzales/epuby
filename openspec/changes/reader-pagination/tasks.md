# Tasks

## 1. Leseposition als Seite (DB & Repository)

- [ ] 1.1 `reading_positions` in `epuby/db/schema.sql` um `page INTEGER NOT NULL DEFAULT 0` ergänzen (`scroll_offset` bleibt für alte Backups) und idempotente Migration in `Repository._migrate()` ergänzen; verifiziert durch Test mit Alt-DB ohne `page`-Spalte.
- [ ] 1.2 `Repository.save_reading_position(book_id, chapter, page)` und `get_reading_position` auf `(chapter, page)` umstellen; bestehende Tests in `tests/test_epuby.py` und `tests/test_ui_smoke.py` anpassen, Roundtrip + Cascade + Alt-Daten-Fallback testen; `.venv/bin/python -m unittest discover -s tests` und `.venv/bin/ruff check . && .venv/bin/ruff format --check .` sauber.

## 2. Framework-freie Seitenlogik

- [ ] 2.1 `epuby/ui/pagination.py` mit `page_count`, `page_offset`, `page_from_offset`, `clamp_page`, `next_position`/`prev_position` (Kapitelgrenzen, Buchgrenzen), `page_label` anlegen; verifiziert durch `tests/test_pagination.py` (Seitenanzahl, Rundung, Kapitelwechsel vor/zurück, Grenzen, Label).
- [ ] 2.2 Modul-Import-Smoke für `epuby.ui.pagination` in `tests/test_ui_smoke.py` ergänzen; `.venv/bin/python -m unittest discover -s tests` und ruff (check + format) sauber.

## 3. Reader-Ansicht umstellen

- [ ] 3.1 `ReaderView` auf Seitenfenster umstellen: `scroll_col` mit fester Höhe = `viewport_dimension`, `ScrollMode.HIDDEN`, `on_scroll` messyt `viewport`/`extent` und Seitenanzahl, `scroll_to` mit `duration` für Seitenwechsel, Snap bei Benutzer-Scrollen; Fallback bei `viewport <= 0`; Kapitelwechsel setzt Seite 0; Positionswiederherstellung nutzt `(chapter, page)`.
- [ ] 3.2 Seiten-Navigation ergänzen: Klick-Zonen links/rechts (auch im Zen-Modus, Mitte frei für Auswahl/Links), sichtbare Seitenanzeige „Seite n von m“ in der Werkzeugleiste, `Bild auf/ab`, `Leertaste`, `Pfeil hoch/runter` im `_on_keyboard`; `Alt+Links/Rechts` bleiben Kapitelwechsel.
- [ ] 3.3 Reader-Tests in `tests/test_ui_smoke.py` um Seitenblättern, Kapitelgrenzen, Klick-Zonen, Messung/Resize, Positionsspeicherung und Zen erweitern; `.venv/bin/python -m unittest discover -s tests` und ruff (check + format) sauber.

## 4. Tastaturhilfe, Doku & Stand

- [ ] 4.1 `F1`-Hilfe (`epuby/ui/components/shortcuts.py`) und Tooltips um die Seiten-Kürzel ergänzen; Tests in `tests/test_shortcuts.py` und `tests/test_ui_smoke.py` anpassen; Tests + ruff sauber.
- [ ] 4.2 README (Tastenkürzel-Tabelle, manuelle GUI-Prüfpunkte), `KONZEPT.md` (Umsetzungsstand, Grenzen des Markdown-Readers) und `ARCHITEKTUR.md` (Datenmodell `reading_positions.page`) fortschreiben; verifiziert durch Sichtprüfung der Abschnitte, ruff (check + format) sauber.
- [ ] 4.3 Todo **32** in `todos.md` als erledigt markieren und Verweis auf den Change ergänzen; verifiziert durch `git diff todos.md`.

## 5. Integration & Abschluss

- [ ] 5.1 Gesamtlauf `.venv/bin/python -m unittest discover -s tests`, `.venv/bin/ruff check .`, `.venv/bin/ruff format --check .` und `openspec validate reader-pagination --strict` sauber; Änderungen auf Branch `reader` committen.

## Workflow follow-up

- Review durch den Nutzer, danach Change implementieren/validieren und archivieren (Deltas in Baseline-Specs mergen).
