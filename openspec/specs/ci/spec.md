# ci Specification

## Purpose

Automatisierte Qualitäts-Gates prüfen jede Änderung an `main` und in Pull
Requests auf beiden Zielplattformen, bevor sie gemergt oder veröffentlicht wird.

## Requirements

### Requirement: Qualitäts-Gates bei Push und Pull Request
Die CI SHALL bei jedem Push auf `main` und bei jedem Pull Request automatisch
die statischen Code-Prüfungen (Lint und Format) sowie die gesamte
Unit-Test-Suite ausführen und Verstöße als fehlgeschlagenen Check melden. Die
Qualitäts-Gates SHALL dabei kein Release erstellen oder verändern.

#### Scenario: Sauberer Push
- **WHEN** ein Commit auf `main` gepusht wird und Lint, Format und alle Tests bestehen
- **THEN** ist der CI-Check grün

#### Scenario: Lint- oder Format-Verstoß
- **WHEN** gepushter Code gegen die Lint- oder Format-Regeln verstößt
- **THEN** schlägt die CI fehl und der Verstoß ist im Protokoll erkennbar

#### Scenario: Fehlgeschlagener Test
- **WHEN** mindestens ein Unit-Test fehlschlägt
- **THEN** schlägt die CI fehl, auch wenn Lint und Format sauber sind

#### Scenario: Pull Request
- **WHEN** ein Pull Request geöffnet oder aktualisiert wird
- **THEN** laufen dieselben Prüfungen gegen den PR-Stand und melden das Ergebnis am PR

#### Scenario: Kein Release aus der CI
- **WHEN** die Qualitäts-Gates laufen (grün oder rot)
- **THEN** wird kein Release erstellt, ersetzt oder gelöscht

### Requirement: Prüfung auf beiden Zielplattformen
Die Qualitäts-Gates SHALL auf Linux und Windows ausgeführt werden, damit
plattformspezifische Fehler (z. B. Pfadbehandlung oder Laufzeit-Bibliotheken)
vor dem Merge auffallen.

#### Scenario: Nur Windows fehlschlägt
- **WHEN** eine Änderung die Tests nur auf Windows fehlschlagen lässt
- **THEN** ist der Windows-Job rot, der Linux-Job grün und der Gesamt-Check fehlgeschlagen

#### Scenario: Beide Plattformen grün
- **WHEN** Lint, Format und Tests auf Linux und Windows bestehen
- **THEN** ist der CI-Check grün
