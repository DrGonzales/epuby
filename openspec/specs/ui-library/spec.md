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

### Requirement: Mehrfachauswahl
Die Bibliothek SHALL einen Auswahl-Modus mit Checkboxen an Kacheln/Zeilen und
einer Auswahl-Leiste (Anzahl + Aktionen: Exportieren, Bearbeiten, Löschen,
Auswahl aufheben) bieten. Die Auswahl bleibt bei Suche, Filter- und
Ansichtswechsel erhalten; „Alle auswählen“ bezieht sich auf die aktuell
angezeigten Bücher.

#### Scenario: Zwei Bücher auswählen
- **WHEN** der Nutzer im Auswahl-Modus zwei Checkboxen aktiviert
- **THEN** zeigt die Auswahl-Leiste „2 ausgewählt“ und die Aktionen sind verfügbar

#### Scenario: Auswahl überlebt Filterwechsel
- **WHEN** Bücher ausgewählt sind und der Nutzer Suche/Filter ändert
- **THEN** bleiben die zuvor gewählten Bücher ausgewählt (auch wenn ausgeblendet)

#### Scenario: Auswahl aufheben
- **WHEN** der Nutzer „Auswahl aufheben“ klickt oder den Auswahl-Modus verlässt
- **THEN** ist die Auswahl leer und die Leiste verschwindet

### Requirement: Kontextmenü
Kacheln und Zeilen SHALL ein Rechtsklick-Menü bieten: Exportieren, Löschen (mit
Rückfrage), Serie/Tags bearbeiten, Internet-Suche nach Titel bzw. Autor. Gehört
das angeklickte Buch zur aktiven Auswahl, wirken die Aktionen auf die gesamte
Auswahl. Die Internet-Suche öffnet den System-Browser mit einer Suchanfrage.

#### Scenario: Rechtsklick auf ein einzelnes Buch
- **WHEN** der Nutzer ohne aktive Auswahl ein Buch rechtsklickt und „Exportieren …“ wählt
- **THEN** öffnet sich der Export-Dialog für dieses Buch

#### Scenario: Rechtsklick auf ein ausgewähltes Buch
- **WHEN** mehrere Bücher ausgewählt sind und der Nutzer eines davon rechtsklickt und „Löschen“ wählt
- **THEN** erscheint eine gemeinsame Rückfrage für alle ausgewählten Bücher

#### Scenario: Internet-Suche
- **WHEN** der Nutzer „Internet-Suche: Titel“ wählt
- **THEN** öffnet sich der System-Browser mit einer Suche nach dem Buchtitel

### Requirement: Über-Dialog mit App- und Laufzeitinformationen

Die AppBar SHALL einen Info-Zugang bieten, der einen Dialog „Über epuby“ mit
App-Version, Flet- und Python-Version, DB-Pfad, Archiv-Pfad, Lizenz (Apache 2.0)
und Repository-Link öffnet. Die App-Version stammt aus den installierten
Paketmetadaten; fehlen sie (Quellstart ohne Installation), SHALL `0.1.0`
angezeigt werden.

#### Scenario: Dialog öffnen
- **WHEN** der Nutzer den Info-Button in der AppBar klickt
- **THEN** erscheint „Über epuby“ mit App-Version, Flet-/Python-Version, DB- und Archiv-Pfad, Lizenz und Repository-Link

#### Scenario: Versions-Fallback ohne Paketmetadaten
- **WHEN** die installierten Paketmetadaten fehlen
- **THEN** zeigt der Dialog als App-Version `0.1.0`

#### Scenario: Repository-Link öffnen
- **WHEN** der Nutzer den GitHub-Link im Dialog anklickt
- **THEN** öffnet sich `https://github.com/DrGonzales/epuby` im Standardbrowser

#### Scenario: Dialog schließen
- **WHEN** der Nutzer „Schließen“ klickt
- **THEN** wird der Dialog geschlossen und die Bibliothek bleibt unverändert

### Requirement: App-Version im Header

Das Badge in der AppBar SHALL die laufende App-Version im Format `vX.Y.Z`
anzeigen (aus den installierten Paketmetadaten, Fallback `v0.1.0`); der
bisherige Platzhalter „M1 · SQLite“ SHALL entfallen.

#### Scenario: Header zeigt Version
- **WHEN** die Bibliothek geladen ist
- **THEN** zeigt das Badge in der AppBar `v0.1.0` bzw. die installierte Version statt „M1 · SQLite“

#### Scenario: Quellstart ohne Metadaten
- **WHEN** die Paketmetadaten fehlen
- **THEN** zeigt das Badge `v0.1.0`
