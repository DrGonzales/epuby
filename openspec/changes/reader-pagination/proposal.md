# Proposal: Seitenblättern im Reader (gesamtes Buch)

## Why

Der aktuelle Reader rendert pro Kapitel ein einziges scrollbares Markdown-Control;
ein „Seite umblättern“ über Kapitelgrenzen hinweg existiert nicht (Todo **32** in
`todos.md`). Damit fühlt sich das Lesen längerer EPUBs nicht wie ein E-Book-Reader
an. Die frühere Entscheidung „Paginierung verworfen“ (Todo 17b / KONZEPT §10) wird
hiermit revidiert: Die Machbarkeit mit der installierten Flet-Version 1.1.4 wurde
geprüft und ist gegeben (`OnScrollEvent` liefert `viewport_dimension` und
`extent_total`, `ScrollableControl.scroll_to()` bewegt die Ansicht pixelgenau).

## What Changes

- **Seitenweises Blättern über das gesamte Buch**: Die Lesefläche zeigt genau eine
  Seite in Höhe der sichtbaren Fläche; „Weiter/Zurück“ blättert innerhalb des
  Kapitels und wechselt an Kapitelgrenzen automatisch zum nächsten/vorherigen
  Kapitel (Seite 0 bzw. letzte Seite), nicht nur kapitelweise.
- **Umbruch an die sichtbare Lesefläche**: Seitenhöhe = gemessene
  `viewport_dimension`; Seitenanzahl je Kapitel aus der tatsächlich gerenderten
  Inhaltshöhe (`ceil(extent_total / viewport_dimension)`) – damit funktionieren
  Überschriften, Absätze, Bilder, Tabellen und Fenster-/Breiten-/Schriftänderungen
  ohne eigene Text-Höhenschätzung.
- **Navigation**: Tastatur (`Bild auf/ab`, `Leertaste`, `Pfeil hoch/runter`) und
  Klick-Zonen am linken/rechten Rand der Lesefläche blättern eine Seite; die
  Kapitelwahl und `Alt+Links`/`Alt+Rechts` bleiben erhalten; Seitenanzeige in der
  Werkzeugleiste („Seite n von m“).
- **Leseposition als Seite**: `reading_positions` speichert `chapter` + `page`
  statt Scroll-Offset (additive, idempotente Migration; alte Offsets verfallen auf
  Seite 0). Beim Löschen eines Buchs wird die Position weiterhin per Cascade entfernt.
- **Zen-Modus**: Blättern und Klick-Zonen funktionieren auch im Zen-Modus.

**Scope:** Reader-Ansicht, Leseposition in DB/Repository, Reader-Tastenkürzel,
Hilfe-/GUI-Doku, Tests, Specs, Todo 32.
**Out-of-Scope:** Zwei-Spalten-Layout, Lesezeichen, Fortschritt in Prozent,
EPUB-Original-CSS (weiterhin „Extern öffnen“), Änderungen an EPUB-Dateien.

## Capabilities

### New Capabilities
- (keine)

### Modified Capabilities
- `reader`: Seitenweises Blättern über alle Kapitel, Umbruch an die sichtbare
  Fläche, Klick-Zonen, Seitenanzeige und Leseposition als Kapitel + Seite statt
  Scroll-Offset.
- `keyboard-shortcuts`: `Bild auf/ab`, `Leertaste`, `Pfeil hoch/runter` blättern
  im Reader eine Seite statt nativ innerhalb des Kapitels zu scrollen;
  `Alt+Links`/`Alt+Rechts` und `F1`-Hilfe bleiben erhalten.

## Impact

- `epuby/ui/views/reader.py`: `ReaderView` auf Seitenmodus umstellen (Messung über
  `OnScrollEvent`, `scroll_to`, Klick-Zonen, Seitenanzeige, Fenster-/Design-Änderungen).
- `epuby/ui/pagination.py` (neu): framework-freie Seiten-/Kapitel-Logik
  (Seitenanzahl, Weiter/Zurück über Kapitelgrenzen, Positionsbegrenzung).
- `epuby/db/schema.sql`, `epuby/db/repository.py`: Spalte `page` in
  `reading_positions`, idempotente Migration, `save_reading_position`/`get_reading_position`
  auf Seiten umstellen.
- `epuby/ui/shortcuts.py`, `epuby/ui/components/shortcuts.py`, `README.md`,
  `KONZEPT.md`, `todos.md`: Kürzel, Hilfe, manuelle Prüfpunkte und Stand fortschreiben.
- `tests/`: neue Tests für Seitenlogik und Reader-Blättern; bestehende
  Lesepositions-/Scroll-Tests umstellen.
