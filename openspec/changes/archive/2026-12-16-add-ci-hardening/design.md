# Design

## Context

Siehe proposal.md („Why"). Bestand: `.github/workflows/release.yml` baut bei
jedem Push auf `main` (ubuntu-22.04 + windows-latest, Python 3.12,
`pip install -e ".[dev]"` + PyInstaller) und ersetzt das „latest“-Release;
Tests laufen dort nur als Vorstufe des Builds. Lint/Format werden in CI nicht
geprüft. Die GUI ist headless nicht startbar; alle 132 Tests laufen ohne Fenster
(Stub-Page/Import-Smoke), auch auf Windows. Der bekannte Mint/EGL-Befund ist
bereits per `epuby/core/runtime.py` behoben und durch `tests/test_runtime.py`
abgedeckt.

## Goals / Non-Goals

**Goals:**

- Schnelle, verbindliche Qualitäts-Gates (Lint, Format, Tests) für `main` und
  PRs auf beiden Zielplattformen.
- Gleiche Umgebungsbedingungen wie der Release-Build (OS, Python), damit
  CI-Ergebnisse auf den Build übertragbar sind.
- Eine auffindbare, abhakbare manuelle Checkliste für alles, was headless
  nicht prüfbar ist (Binary-Start, Dialoge, Pfade, Vollbild).

**Non-Goals:**

- Kein Binary-Build in der CI (bleibt der Release-Pipeline vorbehalten).
- Kein Umverdrahten der Release-Trigger (Todo 27), keine Release-Änderung.
- Keine neuen Test-Frameworks oder Tools über den bestehenden Dev-Stack hinaus.

## Decisions

1. **Eigenständige `ci.yml` statt Erweiterung von `release.yml`.**
   Qualitäts-Gates und Release sind getrennte Anliegen: CI muss auch bei PRs
   laufen, der Release nur bei `main`-Push (später nur bei Tags, Todo 27).
   Alternative „Lint in den Release-Job einbauen" verworfen: kein PR-Trigger,
   unnötig teurer Build pro Prüfung, Vermischung der Verantwortlichkeiten.

2. **Matrix ubuntu-22.04 + windows-latest, Python 3.12.**
   Identisch zum Release-Build: ubuntu-22.04 wegen älterer glibc (2.35) und
   passendem Flet-Client; Windows deckt Pfad-/Laufzeit-Eigenheiten ab
   (`runtime.py`, `%USERPROFILE%`, Dateisperren). Alternative ubuntu-latest
   verworfen: würde vom Build-Umfeld abweichen. macOS ist keine Zielplattform.

3. **Kein Build in der CI.** Tests sind headless und billig (~1–2 min pro Job);
   ein PyInstaller-Build dauert deutlich länger und prüft nichts, was die
   manuelle Checkliste nicht besser abdeckt. Der Build bleibt in
   `release.yml` (dort laufen Tests weiterhin vor dem Build).

4. **Setup wie im Release: `pip install -e ".[dev]"`, pip-Cache,
   `actions/checkout@v4` + `actions/setup-python@v5`.** Ruff kommt aus dem
   Dev-Extra; keine zusätzlichen Abhängigkeiten. PyYAML ist transitiv in der
   venv vorhanden und wird nur einmalig zur YAML-Syntaxprüfung der Workflows
   genutzt (keine neue Projekt-Dependency).

5. **Concurrency und Permissions:** Gruppe `ci-${{ github.ref }}` mit
   `cancel-in-progress: true` (überholte Läufe werden abgebrochen, spart
   Windows-Minuten); `permissions: contents: read` (CI braucht keine
   Schreibrechte). `fail-fast: false` in der Matrix, damit ein Plattform-Fehler
   das Ergebnis der anderen nicht verdeckt.

6. **Checkliste als README-Abschnitt** direkt unter „Manuelle GUI-Prüfung"
   („Build-&-Release-Checkliste"), mit Checkboxen zum Abhaken pro Release.
   Alternative separate Datei verworfen: eine Quelle, auffindbar beim Bauen.

## Risks / Trade-offs

- **Windows-Runner langsam/instabil (Flet-Installation)** → pip-Cache,
  `fail-fast: false`; Tests brauchen keine GUI und laufen auch ohne
  Flet-Client-Start (reine Import-/Stub-Tests).
- **CI grün, aber Binary defekt** (kein Build in CI) → Release-Pipeline testet
  und baut weiterhin; manuelle Checkliste vor jedem Tag (Todo 27) prüft das
  gebaute Artefakt auf jungfräulichem System.
- **Doppel-Läufe bei PRs aus demselben Repo** (Push- und PR-Trigger) →
  Concurrency-Gruppe bricht überholte Läufe ab; akzeptabler Rest.
- **Ruff-Version driftet lokal vs. CI** (Dev-Extra ist eine Range) → beide
  nutzen dieselbe Range; bei Bedarf später pinnen (eigenes Todo, kein Blocker).

## Migration Plan

Rein additiv: `ci.yml` kommt neu hinzu, `release.yml` bleibt unverändert.
Rollback = Datei entfernen. Keine Daten-, Konfig- oder Code-Migration.