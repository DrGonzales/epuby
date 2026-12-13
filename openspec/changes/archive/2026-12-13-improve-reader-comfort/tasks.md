# Tasks: improve-reader-comfort

## 1. Core: Lesetext-Beginn

- [x] 1.1 `EpubReader.first_content_index()` in `epuby/core/reader.py` implementieren: führende Kapitel anhand normalisierter TOC-Titel überspringen, beim ersten Lesetext-Kapitel stoppen, Fallback 0.
- [x] 1.2 Tests mit synthetischen EPUBs: Frontmatter vor Kapitel 1, nur Frontmatter, EPUB ohne TOC (generische Titel), normaler Start.
- [x] 1.3 `.venv/bin/python -m unittest discover -s tests` und `.venv/bin/ruff check .` / `ruff format --check .` grün.

## 2. DB: Leseposition und Einstellungen

- [x] 2.1 Tabelle `reading_positions` in `epuby/db/schema.sql` ergänzen (`book_id` PK, FK auf `books` mit `ON DELETE CASCADE`, `chapter`, `scroll_offset`, `updated_at`).
- [x] 2.2 `Repository.__init__` um `PRAGMA foreign_keys=ON` erweitern; `get_reading_position()` und `save_reading_position()` (UPSERT) ergänzen.
- [x] 2.3 Tests: Speichern/Lesen/Überschreiben, Cascade beim Löschen eines Buchs, `settings`-Roundtrip für Reader-Schlüssel.
- [x] 2.4 Tests und ruff grün.

## 3. Theme: Lesepalette

- [x] 3.1 In `epuby/ui/theme.py` Presets `hell`, `sepia`, `dunkel` und `reader_palette(scheme, temperature)` implementieren; Textfarbe kontrastsicher ableiten.
- [x] 3.2 Tests: alle Schemata bei kalter/neutraler/warmer Temperatur, Kontrastverhältnis ≥ 4.5:1, unbekanntes Schema fällt auf `hell` zurück.
- [x] 3.3 Tests und ruff grün.

## 4. ReaderView

- [x] 4.1 `ReaderView` in `epuby/ui/views/reader.py`: eigene Kopfleiste (Zurück, Titel, Kapitelwahl, vor/zurück, Schriftgröße, Schema/Temperatur), zentrierte Lesespalte mit begrenzter Breite und Serif-Typografie.
- [x] 4.2 Frontmatter-Start über `first_content_index()` verwenden; Kapitelwahl und Links scrollen weiterhin an den Kapitelanfang.
- [x] 4.3 Leseposition beim Öffnen laden, bei `ScrollType.END` und beim Verlassen speichern, Scrollposition nach dem Layout wiederherstellen.
- [x] 4.4 Darstellungseinstellungen aus `settings` laden und bei Änderung speichern; „Extern öffnen“ beibehalten.
- [x] 4.5 UI-Smoke: `ReaderView` mit Stub-Page konstruierbar, Import-Smoke bleibt grün.
- [x] 4.6 Tests und ruff grün.

## 5. App-Wiring und Abschluss

- [x] 5.1 `epuby/ui/app.py`: Reader öffnet als Ansicht (AppBar und Page-Inhalte tauschen), Zurück stellt Bibliothek samt Zustand wieder her; Detail-Dialog wird beim Lesen geschlossen.
- [x] 5.2 Manueller Smoke-Test mit echter GUI: Öffnen, Kapitelwechsel, Schrift/Schema/Temperatur, Zurück, erneut öffnen (Position und Einstellungen).
- [x] 5.3 `todos.md` (17 ohne Paginierung) und ggf. `KONZEPT.md` §10 auf den neuen Stand bringen.
- [x] 5.4 Gesamtlauf: 86+ Tests grün, `ruff check .` und `ruff format --check .` sauber.
- [x] 5.5 Commit nach Konvention (z. B. `feat(reader): Leseansicht mit Theme und Leseposition`).

## 6. Lesebreite (Textlaufweite)

- [x] 6.1 Lesebreite als Setting `reader.line_width` (480–900 px, Default 720, Schritt 20) laden, begrenzen und auf die Lesespalte anwenden.
- [x] 6.2 Regler mit Wertanzeige in die Werkzeugleiste integrieren; Werkzeugleiste bei schmalem Fenster umbrechen lassen.
- [x] 6.3 Tests: Default, Begrenzung, sofortige Wirkung, Persistenz und Wiederherstellung nach Neustart.
- [x] 6.4 Manueller GUI-Smoke: Breite schmal/breit, Schriftgröße, Zurück und erneutes Öffnen.
- [x] 6.5 Tests und ruff grün.
- [x] 6.6 Commit nach Konvention (z. B. `feat(reader): Lesebreite einstellbar`).
