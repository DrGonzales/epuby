# Spec Delta: delete-trash

## ADDED Requirements

### Requirement: Mehrfach-Löschen
Die App SHALL eine Auswahl von Büchern mit einer gemeinsamen Rückfrage löschen
(Anzahl wird genannt); alle DB-Einträge werden entfernt und alle EPUB-Dateien
nummerierungssicher in den Papierkorb (`.trash/`) verschoben.

#### Scenario: Drei Bücher auf einmal löschen
- **WHEN** drei Bücher ausgewählt sind und der Nutzer die gemeinsame Rückfrage bestätigt
- **THEN** sind alle drei aus der Bibliothek entfernt, ihre Dateien liegen im Papierkorb und die Ansicht aktualisiert sich

#### Scenario: Abbrechen der Mehrfach-Rückfrage
- **WHEN** der Nutzer „Abbrechen“ wählt
- **THEN** bleiben alle ausgewählten Bücher samt Dateien unverändert
