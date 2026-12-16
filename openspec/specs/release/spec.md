# release Specification

## Purpose

Veröffentlicht versionierte, nachvollziehbare Releases der Desktop-App für
Linux und Windows, ausgelöst durch Git-Tags statt durch Pushes auf `main`.

## Requirements

### Requirement: Versioniertes Release per Tag
Ein Push des Tags `vX.Y.Z` SHALL ausführbare Dateien für Linux und Windows
bauen und als GitHub-Release veröffentlichen; die Asset-Dateinamen SHALL die
Version aus dem Tag tragen (`epuby-vX.Y.Z-…`).

#### Scenario: Gültiger Tag
- **WHEN** der Tag `v0.2.0` gepusht wird und die Versionsprüfung besteht
- **THEN** erscheint ein Release „epuby v0.2.0“ mit den Assets `epuby-v0.2.0-linux-x86_64` und `epuby-v0.2.0-windows-x86_64.exe`

#### Scenario: Build beider Plattformen
- **WHEN** das Tag-Release gebaut wird
- **THEN** laufen die Tests vor dem Build auf Linux und Windows, und beide Builds müssen erfolgreich sein, damit das Release veröffentlicht wird

### Requirement: Versionsprüfung vor dem Build
Der Release-Workflow SHALL den Tag mit der Version in `pyproject.toml`
vergleichen und bei Abweichung vor Build und Release abbrechen.

#### Scenario: Tag ohne Version-Bump
- **WHEN** der Tag `v0.2.0` gepusht wird, `pyproject.toml` aber noch `0.1.0` enthält
- **THEN** schlägt der Workflow vor dem Build fehl und es wird kein Release erstellt

#### Scenario: Passender Tag
- **WHEN** Tag und `pyproject.toml`-Version übereinstimmen
- **THEN** geht der Workflow zu Build und Release weiter

### Requirement: Tag-Info im Release
Das Release SHALL in Titel und Notes die Version bzw. den Tag, einen
Commit-Verweis und eine Zusammenfassung der Änderungen seit dem vorherigen
Release enthalten.

#### Scenario: Release-Notes
- **WHEN** ein Tag-Release veröffentlicht wird
- **THEN** nennen Titel/Notes Version und Tag, verweisen auf den Commit und listen die Änderungen seit dem vorherigen Release

### Requirement: Kein Release bei main-Push
Ein Push auf `main` SHALL nur die Qualitäts-Gates (CI) auslösen und kein
Release erstellen, ersetzen oder löschen.

#### Scenario: main-Push
- **WHEN** ein Commit auf `main` gepusht wird
- **THEN** läuft die CI und die Release-Liste bleibt unverändert
