# delete-trash Specification

## Purpose

Löschen ist sicher und umkehrbar: Bücher verschwinden aus der Bibliothek, die
Dateien bleiben im Papierkorb wiederherstellbar.

## Requirements

### Requirement: Löschen nur mit Rückfrage
Die App SHALL vor dem Löschen einen Bestätigungsdialog zeigen, der erklärt, dass
die EPUB in den Papierkorb (`.trash/` im Archiv) wandert und wiederherstellbar ist.

#### Scenario: Abbrechen
- **WHEN** der Nutzer im Bestätigungsdialog „Abbrechen“ wählt
- **THEN** bleiben Buch und Datei unverändert erhalten

#### Scenario: Bestätigen
- **WHEN** der Nutzer „Löschen“ bestätigt
- **THEN** ist der DB-Eintrag entfernt, die Datei liegt im `.trash/`-Ordner und die Ansicht aktualisiert sich

### Requirement: Papierkorb wird vom Sync ignoriert
Der Archiv-Sync SHALL `.trash/` nicht als Bibliotheksbestand behandeln; gelöschte
Bücher kommen beim nächsten Start nicht zurück.

#### Scenario: Sync nach Löschen
- **WHEN** nach einem Löschvorgang der Sync läuft
- **THEN** wird das gelöschte Buch nicht erneut importiert

### Requirement: Kollisionsfreie Papierkorb-Namen
Bei Namensgleichheit im Papierkorb SHALL die Datei nummeriert abgelegt werden
(„name (2).epub“), ohne bestehende Papierkorb-Dateien zu überschreiben.

#### Scenario: Gleichnamiges Buch zweimal gelöscht
- **WHEN** zwei Bücher gleichen Dateinamens nacheinander gelöscht werden
- **THEN** liegen beide Dateien (nummeriert) im Papierkorb
