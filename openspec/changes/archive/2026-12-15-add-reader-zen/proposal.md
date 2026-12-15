# Proposal: add-reader-zen

## Why

Der Reader ist seit `improve-reader-comfort` ruhig und positionstreu, aber Kopf-
und Werkzeugleiste bleiben dauerhaft sichtbar. Für konzentriertes Lesen fehlt ein
Modus, der die Oberfläche auf den Text reduziert. todos.md 18 nennt einen
Zen-Modus für Reader und Verwaltung; dieser Change setzt bewusst nur den
Reader-Teil um (Entscheidung 13.12.2026: Vollbild und Leisten ausblenden, die
Bibliothek folgt später).

## What Changes

- **Zen-Modus im Reader:** AppBar sowie Kapitel-/Darstellungsleiste inklusive
  Trennlinie werden ausgeblendet und das Fenster in den Vollbildmodus versetzt.
  Die Lesefläche, das aktuelle Kapitel und das Lesedesign bleiben unverändert.
- **Einstieg:** eine sichtbare Aktion in der Reader-Kopfleiste aktiviert den
  Modus.
- **Ausstieg:** die Escape-Taste und eine dezente schwebende Schaltfläche
  beenden ihn jederzeit; beim Eintritt erscheint ein kurzer Hinweis.
- **Zustandswiederherstellung:** Beim Verlassen werden der vorherige
  Vollbildzustand und die Leisten wiederhergestellt; Leseposition und
  Einstellungen bleiben erhalten.
- **Sitzungsbezogen:** Zen wird nicht gespeichert; ein neu geöffneter Reader
  startet immer im normalen Modus.
- **Out-of-Scope:** Zen-Modus für Bibliothek/Verwaltung (späterer Change),
  persistenter Zen-Start, Paginierung, Lesezeichen/Notizen, Ausblenden des
  Mauszeigers, Animationen, Änderungen am Lesedesign.
- **Scope:** todos.md 18 (Reader-Teil), KONZEPT.md §10.

## Capabilities

### New Capabilities

- (keine)

### Modified Capabilities

- `reader`: Der Reader erhält einen sitzungsbezogenen Zen-Modus mit Vollbild,
  ausgeblendeten Leisten, sichtbarem Einstieg und sicherem Ausstieg.

## Impact

- `epuby/ui/views/reader.py`: Zen-Zustand, Umschalten, Vollbild, schwebende
  Ausstiegs-Schaltfläche, Escape-Behandlung.
- `epuby/ui/app.py`: voraussichtlich unverändert; der Fensterzustand gehört zur
  Reader-Ansicht.
- `tests/test_ui_smoke.py`: Stub-Page um Fensterzustand erweitern, Eintritt,
  Austritt und Wiederherstellung testen.
- `README.md`, `todos.md`, `KONZEPT.md`: Feature und offenen Bibliotheks-Teil
  dokumentieren.
