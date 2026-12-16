# Proposal

## Why

Die EPUB-Metadaten enthalten Sprachcodes in unterschiedlichen Schreibweisen
(`de`, `de-DE`, `de_DE`, `deu`, `ger`, `DE`). Der Sprachfilter führt aktuell jede
Rohvariante als eigene Option und matcht nur exakt – das Dropdown wird
unübersichtlich, und ein Filter auf `DE` findet keine Bücher mit `deu`. Die
Gruppierung soll ausschließlich in der App (Anzeige und Filter) passieren, nicht
beim Import und ohne DB-Migration (Entscheidung 16.12.2026, Todo 15).

## What Changes

- Neuer framework-freier Mapper in `epuby/core/languages.py`: bildet einen
  Rohwert auf einen kanonischen Sprachcode ab (Primärtag in Großbuchstaben,
  ISO-639-2/B- und /T-Codes auf den 2-Buchstaben-Code: `de`/`de-DE`/`deu`/`ger`
  → `DE`, `en-US`/`eng` → `EN`). Unbekannte Codes werden auf den ersten Subtag
  in Großbuchstaben abgebildet; leere Werte bleiben leer.
- `Repository.language_counts` aggregiert die Zähler auf den kanonischen Code;
  der Sprachfilter matcht über alle Rohwerte einer Gruppe statt exakt.
- Das Sprach-Dropdown zeigt `DE (n)` und filtert alle deutschen Varianten.
- Rohwerte in der DB und der Import bleiben unverändert; Karten- und
  Detailanzeige bleiben zunächst roh (out of scope).
- Tests für Mapping, Aggregation und Filter über Varianten; bestehende
  Erwartungen auf kanonische Codes anpassen.

## Capabilities

### New Capabilities

- (keine)

### Modified Capabilities

- `search-filter`: Der Sprachfilter gruppiert Sprachvarianten auf einen
  kanonischen Code; Optionen und Facetten-Zähler beziehen sich auf die Gruppe,
  die Auswahl filtert alle Rohvarianten ein.

## Impact

- Neue Datei `epuby/core/languages.py`.
- `epuby/db/repository.py`: Sprachfilter in `_where`, `language_counts`
  (SQL-Funktion `language_code` auf der Verbindung registriert).
- `epuby/ui/views/library.py`: unverändert, sofern Dropdown-Werte kanonisch
  geliefert werden (kein Rohwert-Sonderfall).
- Tests: `tests/test_epuby.py` (Mapping, Zähler, Filter), ggf.
  `tests/test_ui_smoke.py` (Dropdown-Option).
- Keine Änderung an `epuby/core/epub.py`, am Import oder am DB-Schema.
