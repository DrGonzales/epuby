# Proposal

## Why

Die Release-Pipeline ersetzt bei jedem Push auf `main` ein „latest“-Release –
dadurch gibt es keine versionierten, nachvollziehbaren Releases, und das README
verspricht einen Automatismus, der mit Todo 27 entfällt. Nutzer-Entscheidung
15.12.2026 (Revision der Entscheidung vom 14.12.): **kein „latest“-Release
mehr**; Releases werden per Tag `vX.Y.Z` gebaut, tragen Tag-Info und versionierte
Assets, und das README pflegt die korrekte Version passend zum Tag. Todo 26
(CI für `main`/PRs) ist umgesetzt und der erste CI-Lauf war grün.

## What Changes

- **`release.yml` umverdrahten:** Trigger nur noch Tag-Push `v*` (main-Push und
  `workflow_dispatch` entfallen; Re-Runs über die Actions-UI). Neuer erster
  Schritt **Versionsprüfung**: Tag `vX.Y.Z` muss exakt `pyproject.version`
  entsprechen, sonst bricht der Workflow vor Build/Release ab.
- **Versionierte Assets:** `epuby-vX.Y.Z-linux-x86_64` bzw.
  `epuby-vX.Y.Z-windows-x86_64.exe` (Matrix ubuntu-22.04 + windows-latest,
  Tests vor dem Build bleiben).
- **Release mit Tag-Info:** `gh release create vX.Y.Z` mit Titel „epuby vX.Y.Z“,
  Notes mit Version/Tag/Commit/Workflow-Run + Plattform-Hinweisen und
  automatisch generiertem Änderungs-Verlauf (`--generate-notes`); kein
  Löschen/Ersetzen eines „latest“-Releases mehr.
- **README Download-Abschnitt:** „latest“-Formulierungen entfernen; Link auf
  die Release-Seite (GitHub „latest release“ = neuestes versioniertes Release),
  aktuelle Version passend zum Tag, Namensschema der Assets und
  **Version-Bump-Prozess** (pyproject bumpen → README-Version pflegen →
  committen → Tag setzen → Tag pushen).
- **Aufräumen:** Altes „latest“-Release samt Tag einmalig entfernen (mit
  Nutzer-Rückfrage), damit die Release-Seite nur versionierte Releases zeigt.
- **Erstes Tag-Release** gemeinsam mit dem Nutzer (Version abstimmen,
  Tag pushen, Lauf und Release prüfen).

**Scope:** Release-Workflow, README-Download/Doku, todos.md 27, KONZEPT §9/§11.
**Out-of-Scope:** About-Dialog (22, danach), Tastenkürzel (28), Sprachcodes (15),
Genre-Filter (19); CI-Workflow `ci.yml` bleibt unverändert; kein App-Code.

## Capabilities

### New Capabilities

- `release`: Versionierte Releases per Git-Tag – Versionsprüfung gegen
  `pyproject.version`, versionierte Assets für Linux/Windows, Release mit
  Tag-Info; `main`-Pushes lösen kein Release mehr aus.

### Modified Capabilities

<!-- Keine: ci (aus add-ci-hardening) beschreibt Qualitäts-Gates und bleibt
     unverändert; keine bestehende Spec ändert Requirements. -->

## Impact

- **Geändert:** `.github/workflows/release.yml`, README (Installation/Download,
  Version-Bump-Prozess), todos.md 27, KONZEPT.md §9/§11.
- **Einmalig:** altes „latest“-Release + Tag entfernt (Nutzer-Rückfrage);
  erstes `vX.Y.Z`-Tag gepusht.
- **Unverändert:** `ci.yml`, App-Code, Dependencies, `scripts/build_desktop.py`
  (Version kommt bereits aus `importlib.metadata` → pyproject).
- **Nutzer sichtbar:** Download-Dateien heißen versioniert; README nennt die
  aktuelle Version; Release-Notes enthalten Tag/Commit/Änderungen.