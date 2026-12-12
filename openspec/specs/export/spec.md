# export Specification

## Purpose

Nutzer können Bücher an einen Zielort kopieren (z. B. E-Reader), ohne den
Archivbestand zu verändern.

## Requirements

### Requirement: Einzel-Export per Dialog
Die App SHALL einen Export-Dialog (Ziel wählen, Dateiname vorschlagen aus
„Titel - Autor.epub“) anbieten; der Startordner ist der konfigurierte Export-Pfad.
Exportiert wird eine Kopie – das Original bleibt im Archiv.

#### Scenario: Export aus Detailansicht oder Liste
- **WHEN** der Nutzer „Exportieren …“ wählt und ein Ziel bestätigt
- **THEN** liegt eine Kopie am Zielort und eine Bestätigung erscheint

### Requirement: Kollisionsbehandlung
Existiert am Ziel eine Datei gleichen Namens, SHALL der Export eine nummerierte
Ausweichdatei („name (2).epub“) erzeugen, statt zu überschreiben.

#### Scenario: Zweiter Export an denselben Ort
- **WHEN** dasselbe Buch erneut an denselben Zielnamen exportiert wird
- **THEN** entsteht „name (2).epub“ und die erste Datei bleibt unverändert
