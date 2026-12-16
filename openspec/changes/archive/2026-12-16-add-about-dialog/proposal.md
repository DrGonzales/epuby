# Proposal

## Why

Die App zeigt nirgends, welche Version läuft, mit welcher Flet-/Python-Version
sie gebaut wurde und wo DB und Archiv liegen. Seit dem ersten Tag-Release
(`v0.1.0`, Todo 27) ist die Version zudem eine echte Release-Angabe – ein
zentraler „Über“-Dialog macht Support und Fehlersuche einfacher (Todo 22).

## What Changes

- Neuer Info-Button in der AppBar (neben Sicherung/Theme) öffnet einen
  „Über epuby“-Dialog.
- Der Dialog zeigt: App-Version (aus den installierten Metadaten, Fallback
  `0.1.0`), Flet- und Python-Version, DB-Pfad, Archiv-Pfad, Lizenz
  (Apache 2.0), GitHub-Link und einen kurzen Danke-Text.
- Der GitHub-Link öffnet das Repository im Standardbrowser; „Schließen“
  schließt den Dialog.
- Das bisherige AppBar-Badge „M1 · SQLite“ zeigt künftig die laufende
  App-Version (`v0.1.0`, aus denselben Metadaten).
- Headless-Test für den Aufbau der Versions-/Pfadangaben und den Dialog.

Out of scope: keine Update-Prüfung, keine Lizenzdatei, keine neuen
Einstellungen.

## Capabilities

### New Capabilities

- (keine)

### Modified Capabilities

- `ui-library`: Die AppBar bietet einen „Über epuby“-Dialog mit App-, Flet- und
  Python-Version, Datenpfaden, Lizenz und Repository-Link; das AppBar-Badge
  zeigt die laufende App-Version.

## Impact

- Neue Datei `epuby/ui/components/about.py` (Aufbau der Angaben + Dialog).
- `epuby/ui/app.py`: Info-Button in der AppBar; Badge „M1 · SQLite“ durch die
  Version ersetzen.
- Tests: `tests/test_about.py` (Angaben, Fallback, Link, Versionslabel) und ggf.
  `tests/test_ui_smoke.py` (Dialog über Stub-Page).
- Dokumentation: `todos.md` 22, `KONZEPT.md` §12-Stand.
- Keine Änderungen an DB, Import/Export oder Release-Workflow.
