# metadata-edit Specification

## Purpose

Nutzer können Metadaten ihrer Bücher direkt in der App pflegen; Änderungen sind
dauerhaft, ohne die EPUB-Dateien zu verändern.

## Requirements

### Requirement: Editierbare Felder im Detail-Dialog
Der Detail-Dialog SHALL Titel, Autor(en) (kommagetrennt), Serie und Tags
(kommagetrennt) editierbar machen; Datei-Infos (Verlag, Datum, Sprache, Identifier,
Dateiname, Größe, Beschreibung) sind schreibgeschützt angezeigt.

#### Scenario: Speichern einer Änderung
- **WHEN** der Nutzer Titel/Tags ändert und „Speichern“ klickt
- **THEN** wird der Dialog geschlossen, die Änderung ist in der DB gespeichert und die Ansicht aktualisiert

### Requirement: Persistenz nur in der DB
Metadaten-Änderungen SHALL ausschließlich in der DB gespeichert werden; die
EPUB-Datei im Archiv bleibt byte-identisch (Entscheidung 11.12.2026).

#### Scenario: Datei bleibt unangetastet
- **WHEN** Metadaten gespeichert werden
- **THEN** ist der SHA-256 der EPUB-Datei unverändert

### Requirement: Änderungen wirken auf Suche und Filter
Gespeicherte Änderungen SHALL sofort im FTS-Index und in den Filter-Dropdowns
(Autoren, Sprachen) wirksam sein.

#### Scenario: Neuer Tag wird findbar
- **WHEN** ein Tag „fantasy“ gespeichert wird
- **THEN** findet die Volltextsuche nach „fantasy“ das Buch

### Requirement: Gruppen-Metadaten-Änderung
Die App SHALL für eine Auswahl von Büchern einen gemeinsamen Edit-Dialog für
Serie und Tags anbieten; nur ausgefüllte Felder werden auf alle ausgewählten
Bücher angewendet (leere Felder lassen die bestehenden Werte unverändert).
Änderungen wirken nur in der DB und sind sofort in Suche/Filtern wirksam.

#### Scenario: Tags für drei Bücher setzen
- **WHEN** drei Bücher ausgewählt sind und der Nutzer im Gruppen-Dialog Tags „urlaub, favorit“ speichert
- **THEN** haben alle drei Bücher diese Tags (ersetzt bisherige Tags) und sind über „urlaub“ findbar

#### Scenario: Leeres Feld ändert nichts
- **WHEN** im Gruppen-Dialog nur Serie ausgefüllt ist und Tags leer bleibt
- **THEN** bleibt die Serie aller ausgewählten Bücher gesetzt und deren Tags unverändert
