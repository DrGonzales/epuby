# ui-library Specification

## Purpose

Die Bibliotheks-Oberfläche ist modern (Dark Mode default), luftig und robust:
Cover-Raster und Liste bleiben bei jeder Fenstergröße lesbar, der Einstieg
freundliche Atmosphäre.

## Requirements

### Requirement: Raster- und Listenansicht
Die App SHALL eine Cover-Rasteransicht (Kacheln mit Cover, Titel, Autor,
Sprach-Chip, Jahr) und eine Listenansicht (Cover 56×84, Titel, Autor/Sprache/Jahr,
Größe, Lesen- und Export-Buttons) mit Umschalter anbieten; Dark Mode ist Default,
Light/Dark zur Laufzeit umschaltbar.

#### Scenario: Ansichtswechsel
- **WHEN** der Nutzer den Ansichts-Button klickt
- **THEN** wechselt die Darstellung zwischen Raster und Liste, Suche/Filter bleiben wirksam

### Requirement: Kein Textüberlauf im Raster
Raster-Kacheln SHALL ihren Textblock innerhalb der Kachelgrenzen halten, auch
wenn Spalten schmaler werden (Cover füllt den Restplatz, Titel max. 2 Zeilen mit
Ellipsis).

#### Scenario: Schmales Fenster
- **WHEN** das Fenster so schmal ist, dass Kacheln schrumpfen
- **THEN** bleibt aller Text innerhalb der Kachel und wird ggf. mit Ellipsis gekürzt

### Requirement: Detailansicht mit Aktionsleiste
Der Detail-Dialog SHALL links das Cover, rechts Metadaten (editierbar +
Datei-Infos) und unten eine Aktionsleiste zeigen: Löschen (links, mit Rückfrage),
Zurück, Exportieren, Lesen, Speichern.

#### Scenario: Löschen aus der Detailansicht
- **WHEN** der Nutzer „Löschen“ klickt
- **THEN** erscheint die Rückfrage (siehe delete-trash), erst danach wird gelöscht

### Requirement: Splashscreen zum Start
Die App SHALL beim Start einen Splashscreen mit „Happy reading“ und dem
Jahreszeiten-Bild (meteorologische Monate, aus `resources/`) zeigen, der nach
2 Sekunden oder per Klick verschwindet.

#### Scenario: Start im Dezember
- **WHEN** die App im Dezember startet
- **THEN** zeigt der Splash das Winter-Bild mit „Happy reading“ und blendet danach aus
