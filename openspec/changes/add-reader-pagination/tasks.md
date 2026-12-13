# Tasks: add-reader-pagination

## 0. Voraussetzung

- [ ] 0.1 `improve-reader-comfort` ist umgesetzt und die Leseansicht mit Leseposition steht.

## 1. Spike mit Entscheidungsgate

- [ ] 1.1 Drei bis fünf repräsentative EPUBs auswählen (kurzes Kapitel, sehr langes Kapitel, Bilder, Listen/Tabellen, Frontmatter).
- [ ] 1.2 Blockbasierten Paginierer als Prototyp in `epuby/core/pagination.py` bauen und headless messen: Textverlust, Seitenfüllung, Umbruchzeit pro Kapitel, Neuumbruchzeit.
- [ ] 1.3 Kapitel = Seite und WebView-Verfügbarkeit gegenprüfen; Messwerte und Go/No-Go in `design.md` nachtragen.
- [ ] 1.4 Bei No-Go: auf Kapitel = Seite zurückfallen und die Grenzen dokumentieren oder das Change stoppen – keine blinde Umsetzung.

## 2. Core: Paginierer

- [ ] 2.1 `split_blocks()` und `paginate()` mit `Page`-Dataclass finalisieren (Überschriften, Listen, Blockquotes, Bilder, Code-Fences, Tabellen als Blöcke).
- [ ] 2.2 Überlange Blöcke an Satz-/Wortgrenzen teilen, Überschriften-Waise vermeiden, Sicherheitsmarge 92 %.
- [ ] 2.3 Tests: kein Textverlust, Seitenbudget, Teilen langer Absätze, leeres Kapitel, Fences/Listen.
- [ ] 2.4 Tests und ruff grün.

## 3. DB: Seite und Fortschritt

- [ ] 3.1 `reading_positions` idempotent um `page` und `progress` erweitern (`_migrate` über `PRAGMA table_info`).
- [ ] 3.2 `get_reading_position()`/`save_reading_position()` um `page` und `progress` erweitern, Abwärtskompatibilität erhalten.
- [ ] 3.3 Tests: Migration einer alten Tabelle, Roundtrip, fehlende Werte, Cascade bleibt intakt.
- [ ] 3.4 Tests und ruff grün.

## 4. ReaderView: Seitenmodus

- [ ] 4.1 Seitenrendering: genau eine Seite als `ft.Markdown` in fester Höhe, Cache pro Kapitel und Layout-Signatur.
- [ ] 4.2 Blättersteuerung inkl. Kapitelgrenzen und deaktiviertem Weiter am Buchende.
- [ ] 4.3 Tastatur über `KeyboardListener` auf der Lesefläche (`ArrowRight`/`ArrowLeft`/`PageDown`/`PageUp`/Space), Fokus nach Klick, tolerante Tastenlabels.
- [ ] 4.4 Fortschrittsanzeige „Seite X von Y“ plus Buchfortschritt.
- [ ] 4.5 Neuumbruch bei `WindowEventType.RESIZED` und Schriftänderung, entprellt, Position über `progress` halten.
- [ ] 4.6 Modusumschaltung Scrollen ↔ Seiten inkl. Positionsabbildung; `reader.mode` laden/speichern.
- [ ] 4.7 Leseposition im Seitenmodus speichern/wiederherstellen.
- [ ] 4.8 UI-Smoke: Konstruktion mit Stub-Page, Tastenabbildung als reine Funktion testen.
- [ ] 4.9 Tests und ruff grün.

## 5. Abschluss

- [ ] 5.1 Manueller Smoke-Test: 3–5 EPUBs, Blättern, Kapitelgrenzen, Buchende, Resize, Schriftgröße, Moduswechsel, Neustart.
- [ ] 5.2 `todos.md` 17 (Paginierung) und ggf. `KONZEPT.md` §10 aktualisieren.
- [ ] 5.3 Gesamtlauf: alle Tests grün, `ruff check .` und `ruff format --check .` sauber.
- [ ] 5.4 Commit nach Konvention (z. B. `feat(reader): Seitenmodus mit Fortschritt und Tastatur`).
