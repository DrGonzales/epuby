# Tasks: improve-reader-comfort

## 1. Core: Lesetext-Beginn

- [ ] 1.1 `EpubReader.first_content_index()` in `epuby/core/reader.py` implementieren: führende Kapitel anhand normalisierter TOC-Titel überspringen, beim ersten Lesetext-Kapitel stoppen, Fallback 0.
- [ ] 1.2 Tests mit synthetischen EPUBs: Frontmatter vor Kapitel 1, nur Frontmatter, EPUB ohne TOC (generische Titel), normaler Start.
- [ ] 1.3 `.venv/bin/python -m unittest discover -s tests` und `.venv/bin/ruff check .` / `ruff format --check .` grün.

## 2. DB: Leseposition und Einstellungen

- [ ] 2.1 Tabelle `reading_positions` in `epuby/db/schema.sql` ergänzen (`book_id` PK, FK auf `books` mit `ON DELETE CASCADE`, `chapter`, `scroll_offset`, `updated_at`).
- [ ] 2.2 `Repository.__init__` um `PRAGMA foreign_keys=ON` erweitern; `get_reading_position()` und `save_reading_position()` (UPSERT) ergänzen.
- [ ] 2.3 Tests: Speichern/Lesen/Überschreiben, Cascade beim Löschen eines Buchs, `settings`-Roundtrip für Reader-Schlüssel.
- [ ] 2.4 Tests und ruff grün.

## 3. Theme: Lesepalette

- [ ] 3.1 In `epuby/ui/theme.py` Presets `hell`, `sepia`, `dunkel` und `reader_palette(scheme, temperature)` implementieren; Textfarbe kontrastsicher ableiten.
- [ ] 3.2 Tests: alle Schemata bei kalter/neutraler/warmer Temperatur, Kontrastverhältnis ≥ 4.5:1, unbekanntes Schema fällt auf `hell` zurück.
- [ ] 3.3 Tests und ruff grün.

## 4. ReaderView

- [ ] 4.1 `ReaderView` in `epuby/ui/views/reader.py`: eigene Kopfleiste (Zurück, Titel, Kapitelwahl, vor/zurück, Schriftgröße, Schema/Temperatur), zentrierte Lesespalte mit begrenzter Breite und Serif-Typografie.
- [ ] 4.2 Frontmatter-Start über `first_content_index()` verwenden; Kapitelwahl und Links scrollen weiterhin an den Kapitelanfang.
- [ ] 4.3 Leseposition beim Öffnen laden, bei `ScrollType.END` und beim Verlassen speichern, Scrollposition nach dem Layout wiederherstellen.
- [ ] 4.4 Darstellungseinstellungen aus `settings` laden und bei Änderung speichern; „Extern öffnen“ beibehalten.
- [ ] 4.5 UI-Smoke: `ReaderView` mit Stub-Page konstruierbar, Import-Smoke bleibt grün.
- [ ] 4.6 Tests und ruff grün.

## 5. App-Wiring und Abschluss

- [ ] 5.1 `epuby/ui/app.py`: Reader öffnet als Ansicht (AppBar und Page-Inhalte tauschen), Zurück stellt Bibliothek samt Zustand wieder her; Detail-Dialog wird beim Lesen geschlossen.
- [ ] 5.2 Manueller Smoke-Test mit echter GUI: Öffnen, Kapitelwechsel, Schrift/Schema/Temperatur, Zurück, erneut öffnen (Position und Einstellungen).
- [ ] 5.3 `todos.md` (17 ohne Paginierung) und ggf. `KONZEPT.md` §10 auf den neuen Stand bringen.
- [ ] 5.4 Gesamtlauf: 86+ Tests grün, `ruff check .` und `ruff format --check .` sauber.
- [ ] 5.5 Commit nach Konvention (z. B. `feat(reader): Leseansicht mit Theme und Leseposition`).
