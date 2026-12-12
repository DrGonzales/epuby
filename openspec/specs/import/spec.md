# import Specification

## Purpose

EPUBs ohne Terminal in die Bibliothek bringen: Ordner wählen, Dateien sicher ins
Archiv kopieren, Dubletten erkennen und das Ergebnis nachvollziehbar melden.

## Requirements

### Requirement: Ordnerbasierter Import

Die App SHALL das Auswählen eines Quellordners anbieten und alle EPUB-Dateien der
obersten Ebene in das Archiv kopieren. Die Quelldateien bleiben unverändert;
Dateien mit anderer Endung werden ignoriert.

#### Scenario: Drei EPUBs importieren
- **WHEN** der Nutzer einen Ordner mit drei EPUB-Dateien auswählt und den Import bestätigt
- **THEN** liegen drei Kopien im Archiv, die Quelldateien sind unverändert und die Bücher erscheinen in der Bibliothek

#### Scenario: Ordner ohne EPUBs
- **WHEN** der gewählte Ordner keine EPUB-Dateien enthält
- **THEN** erscheint ein Hinweis und am Archiv ändert sich nichts

### Requirement: Namensschema und Kollisionen

Importierte Dateien SHALL als „Titel - Autor.epub“ benannt werden. Existiert der
Zielname bereits mit anderem Inhalt, SHALL eine Nummerierung wie „(2)“ verwendet
werden; vorhandene Dateien dürfen nicht überschrieben werden.

#### Scenario: Namenskonflikt mit anderem Buch
- **WHEN** im Archiv bereits „Titel - Autor.epub“ mit anderem Inhalt liegt
- **THEN** wird die neue Datei als „Titel - Autor (2).epub“ kopiert und die bestehende bleibt unverändert

### Requirement: SHA-256-Dublettenprüfung

Der Import SHALL inhaltlich identische Dateien überspringen – sowohl gegen den
bereits indizierten Bestand als auch innerhalb desselben Import-Laufs. Für eine
sichere Dublette wird nichts kopiert, sondern nur ein Hinweis ausgewiesen.

#### Scenario: Buch bereits vorhanden
- **WHEN** eine ausgewählte Datei denselben SHA-256-Hash wie ein Buch im Bestand hat
- **THEN** wird sie übersprungen, das vorhandene Buch bleibt unverändert und die Rückmeldung nennt sie als Dublette

#### Scenario: Dublette im selben Import
- **WHEN** zwei Dateien im gewählten Ordner inhaltlich identisch sind
- **THEN** wird nur eine kopiert und die zweite als Dublette übersprungen

### Requirement: Ergebnisbericht und Aktualisierung

Der Import SHALL am Ende die Anzahl importierter, übersprungener und
fehlgeschlagener Dateien melden; Fehler einer Datei dürfen die übrigen nicht
abbrechen. Nach dem Import SHALL die Bibliotheksansicht samt Filtern aktualisiert
werden.

#### Scenario: Teilausfall
- **WHEN** eine Datei nicht als EPUB gelesen werden kann und zwei weitere gültig sind
- **THEN** werden die zwei gültigen importiert und der Bericht nennt die fehlerhafte Datei

#### Scenario: Ansicht nach Import
- **WHEN** der Import abgeschlossen ist
- **THEN** zeigt die Bibliothek die neuen Bücher und die Filterwerte enthalten die neuen Autoren und Sprachen
