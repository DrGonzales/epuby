# Design: improve-reader-comfort

## Context

Der Reader ist heute ein `ft.AlertDialog` (`epuby/ui/views/reader.py`) über der
Bibliothek. `EpubReader` (`epuby/core/reader.py`) liefert Kapitel aus der Spine,
TOC-Titel und Markdown pro Kapitel; Extraktion und Bildpfade funktionieren.
`Repository` hat bereits eine `settings`-Tabelle mit `get_setting`/`set_setting`,
aber keine Leseposition. Das App-Layout besteht aus globaler `page.appbar` plus
`LibraryView`-Controls, die direkt an die Page gehängt werden – es gibt keinen
View-Stack.

## Goals / Non-Goals

**Goals:**
- Lesen als ruhige, vollflächige Ansicht mit einstellbarer Lesebreite
- Lesedesign unabhängig vom App-Theme und sitzungsübergreifend
- Direkter Einstieg in den Lesetext statt Frontmatter
- Unterbrechungsfreies Weiterlesen pro Buch
- Kernlogik (Heuristik, Persistenz) headless testbar

**Non-Goals:**
- Paginierung/Umblättern (verworfen; bleibt Scrollen mit gemerkter Position)
- Zen-Modus (todos.md 18), Lesezeichen, Notizen, Markierungen
- Änderungen am EPUB oder werktreues CSS/HTML
- Neubau der App-Navigation als `page.views`-Stack

## Decisions

1. **Reader als Ansicht durch Austausch der Page-Inhalte.**
   `ReaderView` kapselt Kopfleiste und Lesefläche. `app.py` merkt sich die
   Bibliotheks-Controls und ersetzt beim Öffnen `page.appbar` und
   `page.controls`; „Zurück“ stellt beides wieder her. Die `LibraryView`-Instanz
   bleibt am Leben, daher bleiben Filter, Ansicht und Auswahl erhalten. Ein
   Umbau auf `page.views`/Routing wäre größer und bringt hier keinen Nutzen.
   Wird der Reader aus der Detailansicht geöffnet, schließt `page.pop_dialog()`
   zuerst den Detail-Dialog; der Rückweg führt bewusst zur Bibliothek.

2. **Zweistufiges Layout für Lesebreite und Hintergrund.**
   Äußere `Container` füllt die Fläche und trägt die Hintergrundfarbe; innen
   liegt eine zentrierte `Container(width=<Lesebreite>, ...)` mit dem
   scrollenden `Column` und `Markdown`. So bleibt der Hintergrund randlos, der
   Text aber auf eine angenehme Zeilenlänge begrenzt. Die Breite ist per Regler
   zwischen 480 und 900 px einstellbar (Default 720 px, Schrittweite 20 px);
   bei kleinen Fenstern begrenzt die App-Mindestbreite (960 px) die Obergrenze,
   ohne dass die Spalte überläuft.

3. **Typografie über `MarkdownStyleSheet`.**
   Alle Textstile (p, h1–h3, blockquote, a) erhalten eine Serifenschrift
   (`Georgia`/`Noto Serif` mit Fallback), `height=1.7` und die Palettenfarbe.
   Schriftgröße 12–28 px bleibt wie bisher, Default 16 px; Änderungen bauen das
   Stylesheet neu und rufen `md.update()`.

4. **Farbschemata und Temperatur als reine Farbfunktion.**
   `epuby/ui/theme.py` bekommt Presets (`hell`, `sepia`, `dunkel`) mit
   Hintergrund-/Text-/Sekundärfarbe als Hex-Werte und eine Funktion
   `reader_palette(scheme, temperature)`, die den Hintergrund zwischen kalt und
   warm verschiebt und die Textfarbe für ausreichenden Kontrast hält. Die
   Funktion ist ohne Flet-Controls testbar (Kontrastverhältnis ≥ 4.5:1).
   Das Leseschema ist unabhängig von `page.theme_mode`.

5. **Frontmatter-Heuristik im Core.**
   `EpubReader.first_content_index()` prüft nur die führenden Kapitel und
   stoppt beim ersten Kapitel, dessen TOC-Titel nicht nach Frontmatter aussieht.
   Normalisierung: `casefold`, Satzzeichen/Whitespace entfernen. Muster u. a.
   `cover`, `titel`, `title`, `impressum`, `imprint`, `copyright`,
   `urheberrecht`, `rechtlichehinweise`, `disclaimer`, `inhaltsverzeichnis`,
   `contents`, `newsletter`, `mailingliste`. Generische Fallback-Titel
   („Kapitel N“) gelten als Lesetext, damit ein EPUB ohne TOC nicht komplett
   übersprungen wird. Findet die Heuristik nichts, wird Index 0 verwendet.

6. **Leseposition als eigene Tabelle mit Cascade.**
   Neue idempotente Tabelle in `epuby/db/schema.sql`:
   `reading_positions(book_id PRIMARY KEY REFERENCES books(id) ON DELETE CASCADE,
   chapter, scroll_offset, updated_at)`. `Repository` aktiviert nach dem
   Connect `PRAGMA foreign_keys=ON` (SQLite braucht das pro Verbindung) und
   bietet `get_reading_position(book_id)` sowie
   `save_reading_position(book_id, chapter, scroll_offset)` als UPSERT.
   `delete_book` bleibt unverändert; die Cascade räumt die Position mit ab.

7. **Speichern und Wiederherstellen der Scrollposition.**
   `Column.on_scroll` liefert `OnScrollEvent`; gespeichert wird bei
   `ScrollType.END` und beim Verlassen des Readers, nicht bei jedem Pixel.
   Beim Öffnen wird nach dem ersten Layout über
   `page.run_task(_restore_scroll)` und ein kurzes `asyncio.sleep(0)` bzw.
   `sleep(0.05)` zu `scroll_to(offset=...)` gesprungen. Der Offset wird auf
   `>= 0` begrenzt; schlägt das Wiederherstellen fehl, bleibt das Kapitel oben.
   Bewusster Kapitelwechsel scrollt weiterhin auf 0.

8. **Darstellungseinstellungen in `settings`.**
   Schlüssel `reader.scheme`, `reader.temperature`, `reader.font_size` und
   `reader.line_width`. Sie werden beim Aufbau der Ansicht geladen und bei
   Änderung sofort gespeichert (kleine Schreibvorgänge, UI-Thread). Defaults:
   `hell`, `0.0`, `16`, `720`. Die Lesebreite wird auf 480–900 px begrenzt;
   ein Regler mit Wertanzeige stellt sie ein.

## Risks / Trade-offs

- `on_scroll` wird nicht auf jeder Plattform gleich dicht geliefert; das
  Speichern beim Verlassen ist der Fallback, daher darf ein Absturz höchstens
  die letzte Scrollposition kosten.
- `scroll_to` direkt nach `update()` kann ins Leere laufen, wenn das Layout
  noch nicht steht – deshalb der kurze Task und ein toleranter Fallback.
- Sehr breite Bilder im Markdown können die Lesebreite optisch sprengen;
  `Markdown` hat keine Bildbreiten-Steuerung. Das bleibt akzeptiert, der
  externe Reader ist weiterhin der Fallback.
- Die Titel-Heuristik kann ein echtes Kapitel überspringen, wenn es etwa
  „Copyright“ heißt; sie greift nur für die führende Gruppe und ist über die
  Kapitelwahl korrigierbar.

## Migration

Die neue Tabelle entsteht durch `CREATE TABLE IF NOT EXISTS` beim nächsten
Start; bestehende Datenbanken brauchen keinen manuellen Schritt.
`PRAGMA foreign_keys=ON` betrifft nur die neue Beziehung, da das übrige Schema
keine Fremdschlüssel nutzt.

## Testplan

- Core: synthetische EPUBs mit Frontmatter-Titeln, ohne TOC, nur Frontmatter.
- DB: Position speichern/lesen/überschreiben, Cascade beim Löschen, Settings.
- Theme: Paletten-Kontrast für alle Schemata und Temperatur-Extreme.
- UI-Smoke: `ReaderView` importierbar/konstruierbar mit Stub-Page; App-Wiring
  ohne GUI-Start.
