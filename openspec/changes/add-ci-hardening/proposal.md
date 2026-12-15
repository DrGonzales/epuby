# Proposal

## Why

Qualitätsprüfungen laufen bisher nur lokal und als Nebeneffekt der Release-Pipeline:
Jeder Push auf `main` ersetzt sofort das „latest“-Release, aber Lint/Format werden
in CI nirgends geprüft, und Tests laufen nur innerhalb des Build-Jobs. Todo 26
(Entscheidung 14.12.2026) verlangt eine eigenständige CI für `main`/PRs plus eine
manuelle Härtungs-Checkliste. Das ist zugleich die Vorarbeit für Todo 27
(Tag-Releases), bei der `main` nur noch CI auslösen soll.

## What Changes

- **Neuer Workflow `.github/workflows/ci.yml`:** Bei Push auf `main` und bei Pull
  Requests laufen `ruff check .`, `ruff format --check .` und
  `python -m unittest discover -s tests` – auf **ubuntu-22.04 und windows-latest**
  (Matrix), damit plattformspezifischer Code (`runtime.py`, Pfadbehandlung) auf
  beiden Systemen geprüft wird. Python 3.12, pip-Cache, `contents: read`,
  Concurrency-Gruppe gegen Doppel-Läufe.
- **`release.yml` bleibt in diesem Change unverändert** (Windows-Build-Matrix
  bleibt erhalten). Das Umverdrahten der Trigger (`main` → nur CI, Tags →
  Release) ist Todo 27.
- **README:** Die manuelle GUI-Prüfung wird um eine **Build-&-Release-Checkliste**
  ergänzt: Start des gebauten Binarys auf jungfräulichem System, Pfade mit
  Umlauten/Leerzeichen, externes Öffnen, Import-/Export-Dialoge, Vollbild/Zen,
  Konfig-Pfade (Default + portabel), lange Dateinamen. Testzahl-Korrektur
  (125 → 132) nebenbei.
- **Befunde:** Der bekannte Mint/EGL-Befund (gebündelte `libstdc++`) ist bereits
  am 14.12. per `epuby/core/runtime.py` + `tests/test_runtime.py` behoben
  (Commit `202b463`). Weitere Befunde sind nicht bekannt; liefert die Checkliste
  neue, werden kleine Fixes direkt in diesem Change nachgezogen, größere als
  eigenes Todo vorgemerkt.

**Scope:** CI-Workflow, manuelle Checkliste, Doku-Stand (todos.md 26, KONZEPT §9).
**Out-of-Scope:** Tag-Releases (27), About-Dialog (22), Tastenkürzel (28),
Sprachnormalisierung (15); keine App-Code-Änderung außer befundbedingten Fixes.

## Capabilities

### New Capabilities

- `ci`: Automatisierte Qualitäts-Gates (Lint, Format, Tests) auf Linux und
  Windows bei Push auf `main` und bei Pull Requests – verbindliche Prüfung vor
  Merge und Release.

### Modified Capabilities

<!-- Keine: release.yml wird erst in Todo 27 umverdrahtet; keine bestehende
     Spec ändert ihre Requirements. -->

## Impact

- **Neu:** `.github/workflows/ci.yml`; README-Abschnitt „Build-&-Release-Checkliste“.
- **Doku:** todos.md 26 abhaken, KONZEPT.md §9 Stand; README-Testzahl.
- **Unverändert:** App-Code, Dependencies, Datenablage, `release.yml` (Todo 27).
- **GitHub Actions:** jeder Push/PR startet zwei CI-Jobs (Linux + Windows,
  jeweils wenige Minuten); kein Build, kein Release aus der CI heraus.