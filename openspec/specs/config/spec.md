# config Specification

## Purpose

Datenablage und Export-Ziel sind ohne Code-Änderung konfigurierbar; der Umstieg
von portabler Projekt-Ablage auf Home-Defaults verliert keine Daten.

## Requirements

### Requirement: Konfigdatei mit Suchreihenfolge
Die App SHALL die Konfiguration in Reihenfolge `EPUBY_CONFIG` (Env) →
`epuby.toml` im Projektordner (portabel) → `~/epuby/config.toml` (Default) lesen;
eine fehlende Datei wird mit kommentierten Defaults erzeugt.

#### Scenario: Erststart ohne Konfig
- **WHEN** keine Konfigdatei existiert und die App startet
- **THEN** wird `~/epuby/config.toml` mit Defaults angelegt und verwendet

#### Scenario: Portabler Modus
- **WHEN** eine `epuby.toml` mit relativen Pfaden im Projektordner liegt
- **THEN** gelten diese Pfade relativ zur Konfigdatei (Daten bleiben im Projekt)

### Requirement: Pfad-Defaults und Auflösung
Die Defaults SHALL `~/epuby/db` (DB, Cover, Reader-Cache), `~/epuby/archive` und
`~/epuby/export` sein; `~` wird expandiert, relative Pfade relativ zur Konfigdatei
aufgelöst. Nicht gesetzte Schlüssel fallen auf Defaults zurück.

#### Scenario: Teilweise Konfig
- **WHEN** nur `archive` gesetzt ist
- **THEN** kommen DB- und Export-Pfad aus den Defaults

### Requirement: Einmalige, idempotente Migration
Beim App-Start (und CLI-Import ohne `--archive-dir`, außer `--dry-run`) SHALL
vorhandene Projektdaten (`data/`, `archive/`) an die konfigurierten Pfade
verschoben werden – nur wenn das Ziel noch keinen eigenen Bestand hat; beide
Bestände werden nicht gemischt (Warnung im Log).

#### Scenario: Erststart mit Altbestand
- **WHEN** `data/library.db` und Archiv-EPUBs im Projekt liegen und die Ziele leer sind
- **THEN** wandern DB/Cover/Reader-Cache und EPUBs an die neuen Pfade und die App zeigt den migrierten Bestand

#### Scenario: Ziel hat eigenen Bestand
- **WHEN** Ziel-DB und Ziel-Archiv bereits existieren
- **THEN** wird nichts verschoben und eine Warnung geloggt
