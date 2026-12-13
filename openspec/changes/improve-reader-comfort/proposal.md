# Proposal: improve-reader-comfort

## Why

Der Reader funktioniert (Kapitel-Navigation, Markdown, Bilder), ist aber als
Dialog im App-Theme mit voller Fensterbreite auf Dauer unbequem: Zeilen werden
sehr lang, Hintergrund und Typografie lassen sich nicht an das Lesen anpassen,
der Einstieg landet oft im Impressum/Newsletter und der Lesefortschritt geht
beim Schließen verloren. todos.md 17 („Lesefenster-Umbau", ohne Paginierung) und
KONZEPT.md §10 („Leseansicht optimieren") bündeln genau dieses Feedback.

## What Changes

- **Reader als eigene Ansicht** statt Dialog: vollflächige Leseansicht mit
  Kopfleiste (Kapitelwahl, vor/zurück, Schriftgröße, Darstellung) und Rückweg
  zur Bibliothek; Buchkachel/Zeile öffnet sie weiterhin per Klick.
- **Lesetypografie:** zentrierte Lesebreite, großzügiger Zeilenabstand und
  Serif-Schrift als Standard; Schriftgröße bleibt 12–28 px. Die Lesebreite
  (Textlaufweite) ist zwischen 480 und 900 px einstellbar, damit Zeilenlänge
  und Umbruch zum eigenen Lesen passen.
- **Eigenes Farbschema fürs Lesen:** hell (Standard), sepia, dunkel – unabhängig
  vom App-Theme; Hintergrund-Temperatur von kalt bis warm einstellbar,
  Text- und Hintergrundfarbe passen sich an.
- **Frontmatter überspringen:** Beim Öffnen landet der Reader im ersten
  Lesetext-Kapitel (Heuristik über TOC-/Kapiteltitel wie Impressum, Copyright,
  Newsletter, Inhaltsverzeichnis); alle Kapitel bleiben über die Kapitelwahl
  erreichbar, Fallback ist Kapitel 1.
- **Letzte Position merken:** Pro Buch werden Kapitel und Scrollposition
  gespeichert und beim nächsten Öffnen wiederhergestellt.
- **Darstellungs-Einstellungen bleiben erhalten:** Farbschema, Temperatur,
  Schriftgröße und Lesebreite gelten sitzungsübergreifend (SQLite-`settings`).
- **Out-of-Scope:** Paginierung/Umblättern statt Scrollen (verworfen –
  stattdessen gemerkte Leseposition und einstellbare Breite), Zen-Modus
  (todos.md 18), werktreues CSS/HTML (externer Reader bleibt Fallback),
  Lesezeichen/Markierungen/Notizen, Metadaten-Änderungen am EPUB.
- **Scope:** todos.md 17 („Lesefenster-Umbau") ohne Paginierung, KONZEPT.md §10
  „Leseansicht optimieren".

## Capabilities

### New Capabilities

- (keine)

### Modified Capabilities

- `reader`: Der Reader wird eine eigene Ansicht mit eigenem Farbschema,
  einstellbarer Lesebreite, Frontmatter-Überspringen und gespeicherter
  Leseposition.

## Impact

- `epuby/core/reader.py`: Heuristik für den Lesetext-Beginn (Frontmatter
  überspringen); `EpubReader` bleibt framework-unabhängig und API-kompatibel.
- `epuby/db/schema.sql`, `epuby/db/repository.py`: neue Tabelle für die
  Leseposition pro Buch (FK auf `books`, `ON DELETE CASCADE`, idempotente
  Migration); Darstellungs-Einstellungen in `settings`.
- `epuby/ui/views/reader.py`: Umbau Dialog → Ansicht (Kopfleiste, Farbthemen,
  Lesebreiten-Regler, Scroll-Erfassung über `on_scroll`/`scroll_to`).
- `epuby/ui/app.py`: Umschalten Bibliothek ↔ Reader.
- `tests/`: Kapitel-Heuristik, Positions-Persistenz, UI-Smoke mit Stub-Page.
