# Proposal: add-reader-pagination

## Why

Nach `improve-reader-comfort` ist der Reader ruhig und positionstreu, blättert
aber weiterhin nur durch Scrollen. todos.md 17 nennt ausdrücklich „umblättern
statt scrollen“ als Ziel; ohne echte Seiten fühlt sich die Ansicht weiter wie
eine lange Webseite an. Die Technik ist der offene Punkt: Flets Markdown-Control
kann Text nicht messen und nicht paginieren, deshalb braucht es zuerst einen
belastbaren Spike statt einer blinden Umsetzung.

## What Changes

- **Spike mit Entscheidungsgate:** Drei Varianten werden an echten EPUBs
  verglichen – Kapitel = Seite, blockbasierte Paginierung mit Höhenschätzung,
  WebView (verworfen, falls nicht verfügbar). Ergebnis und Messwerte werden in
  `design.md` dokumentiert; ohne bestandenes Gate wird nicht implementiert.
- **Seitenmodus:** Der Reader teilt den Kapiteltext in Seiten und blättert
  vor/zurück, inklusive Übergang zum nächsten bzw. vorherigen Kapitel.
- **Fortschritt:** Anzeige „Seite X von Y“ und Kapitel-/Buchfortschritt.
- **Tastatur:** Pfeil links/rechts, Bild auf/ab und Leertaste blättern, solange
  kein Eingabefeld den Fokus hat.
- **Reaktion auf Layoutänderungen:** Bei Fenstergröße oder Schriftgröße wird
  neu umbrochen; die Leseposition bleibt ungefähr erhalten.
- **Umschaltbarer Modus:** Scrollen und Seitenmodus sind umschaltbar; die Wahl
  wird gespeichert. Schlägt der Spike fehl, bleibt Scrollen der Standard und
  der Seitenmodus wird nicht ausgeliefert.
- **Leseposition im Seitenmodus:** Kapitel, Seite und ein modusübergreifender
  Fortschrittswert werden gespeichert und beim Öffnen bzw. Moduswechsel
  wiederhergestellt.
- **Out-of-Scope:** Zen-Modus (todos.md 18), Lesezeichen/Notizen, Animationen
  beim Umblättern, Werktreue des Originallayouts (externer Reader bleibt
  Fallback), Paginierung im externen Reader.
- **Abhängigkeit:** setzt `improve-reader-comfort` voraus (eigene Ansicht,
  Typografie, Leseposition); die Änderungen bauen darauf auf.

## Capabilities

### New Capabilities

- (keine)

### Modified Capabilities

- `reader`: Der Reader erhält einen seitenweisen Lesemodus mit
  Fortschrittsanzeige, Tastaturblättern, Neuumbruch bei Layoutänderungen und
  modusübergreifender Leseposition.

## Impact

- `epuby/core/pagination.py` (neu): Markdown in Blöcke zerlegen, Seiten packen,
  Übergrößen an Wort-/Satzgrenzen teilen – framework-unabhängig und testbar.
- `epuby/core/reader.py`: ggf. Block-Metadaten für Überschriften/Bilder, damit
  Umbrüche sauber bleiben.
- `epuby/db/schema.sql`, `epuby/db/repository.py`: `reading_positions` um
  `page` und `progress` erweitern (idempotente Migration) und Methoden anpassen.
- `epuby/ui/views/reader.py`: Seitenansicht, Blättersteuerung, Tastatur,
  Fortschritt, Modusumschaltung, Neuumbruch bei `WindowEventType.RESIZED` und
  Schriftänderung.
- `epuby/ui/app.py`: Tastatur-Handler nur im Reader aktiv, nicht in der
  Bibliothek.
- `tests/`: Block-/Seitenbildung ohne Textverlust, Seitengrenzen,
  Positions-Roundtrip und Moduswechsel, UI-Smoke mit Stub-Page.
