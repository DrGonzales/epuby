# export Specification

## Purpose

Nutzer können Bücher an einen Zielort kopieren (z. B. E-Reader), ohne den
Archivbestand zu verändern.

## Requirements

### Requirement: Einzel-Export per Dialog
Die App SHALL einen Export-Dialog (Ziel wählen, Dateiname vorschlagen aus
„Titel - Autor.epub“) anbieten; der Startordner ist der konfigurierte Export-Pfad.
Exportiert wird eine Kopie – das Original bleibt im Archiv. Nach erfolgreichem
Export wird der Zeitpunkt als „Zuletzt exportiert“ vermerkt.

#### Scenario: Export aus Detailansicht oder Kontextmenü
- **WHEN** der Nutzer „Exportieren …“ wählt und ein Ziel bestätigt
- **THEN** liegt eine Kopie am Zielort, eine Bestätigung erscheint und der Export-Zeitstempel des Buches ist gesetzt

### Requirement: Kollisionsbehandlung
Existiert am Ziel eine Datei gleichen Namens, SHALL der Export eine nummerierte
Ausweichdatei („name (2).epub“) erzeugen, statt zu überschreiben.

#### Scenario: Zweiter Export an denselben Ort
- **WHEN** dasselbe Buch erneut an denselben Zielnamen exportiert wird
- **THEN** entsteht „name (2).epub“ und die erste Datei bleibt unverändert

### Requirement: Mehrfach-Export
Die App SHALL alle ausgewählten Bücher per Ordner-Dialog an ein Ziel kopieren
(je Buch „Titel - Autor.epub“, Kollisionsnummerierung), mit Fortschritts- und
Ergebnis-Rückmeldung. Originale bleiben im Archiv; jedes erfolgreich exportierte
Buch erhält einen Export-Zeitstempel.

#### Scenario: Drei Bücher exportieren
- **WHEN** drei Bücher ausgewählt sind und der Nutzer den Massen-Export mit Zielordner bestätigt
- **THEN** liegen drei Kopien im Zielordner und die Rückmeldung nennt die Anzahl

#### Scenario: Namenskonflikt im Zielordner
- **WHEN** eine Zieldatei bereits existiert
- **THEN** wird nummeriert ausgewichen („name (2).epub“) und nichts überschrieben

#### Scenario: Teilausfall
- **WHEN** ein Buch beim Export nicht gelesen werden kann
- **THEN** werden die übrigen Bücher exportiert und die Rückmeldung benennt den Fehler

### Requirement: Export-Vermerk
Die App SHALL pro Buch den letzten erfolgreichen Exportzeitpunkt speichern und
in der Detailansicht als „Zuletzt exportiert“ anzeigen; nie exportierte Bücher
zeigen einen Platzhalter.

#### Scenario: Anzeige nach Export
- **WHEN** ein Buch exportiert wurde und der Nutzer die Detailansicht öffnet
- **THEN** zeigt die Datei-Info das Exportdatum/-uhrzeit

#### Scenario: Nie exportiert
- **WHEN** ein Buch noch nie exportiert wurde
- **THEN** zeigt die Detailansicht „Zuletzt exportiert: –“
