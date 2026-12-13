# Spec Delta

## ADDED Requirements

### Requirement: Seitenmodus
Der Reader SHALL einen seitenweisen Lesemodus anbieten, in dem der Kapiteltext in
Seiten aufgeteilt und seitenweise vor- und zurückgeblättert wird. Am Kapitelende
führt Weiter zur ersten Seite des nächsten Kapitels, am Kapitelanfang führt Zurück
zur letzten Seite des vorherigen.

#### Scenario: Innerhalb eines Kapitels blättern
- **WHEN** der Nutzer im Seitenmodus vor oder zurück blättert
- **THEN** zeigt der Reader die nächste bzw. vorherige Seite desselben Kapitels

#### Scenario: Kapitelgrenze
- **WHEN** der Nutzer auf der letzten Seite eines Kapitels weiterblättert
- **THEN** zeigt der Reader die erste Seite des nächsten Kapitels

#### Scenario: Ende des Buchs
- **WHEN** die letzte Seite des letzten Kapitels erreicht ist
- **THEN** ist Weiter deaktiviert und es wird keine leere Seite angezeigt

### Requirement: Fortschrittsanzeige
Im Seitenmodus SHALL der Reader die aktuelle Seite, die Gesamtzahl der Seiten im
Kapitel und den Fortschritt im Buch anzeigen.

#### Scenario: Fortschritt aktualisieren
- **WHEN** der Nutzer blättert oder das Kapitel wechselt
- **THEN** aktualisieren sich Seitenangabe und Fortschrittsanzeige passend zur neuen Position

### Requirement: Tastaturblättern
Im Seitenmodus SHALL der Reader mit Pfeil rechts, Bild ab und Leertaste vorwärts
sowie mit Pfeil links und Bild auf rückwärts blättern. Hat ein Eingabefeld den
Fokus, SHALL keine Blätteraktion ausgelöst werden.

#### Scenario: Tastatur vorwärts
- **WHEN** der Nutzer im Seitenmodus die rechte Pfeiltaste drückt
- **THEN** wird die nächste Seite angezeigt

#### Scenario: Eingabefeld hat Fokus
- **WHEN** ein Eingabefeld den Fokus hat und der Nutzer eine Blättertaste drückt
- **THEN** bleibt die Seite unverändert

### Requirement: Neuumbruch bei Layoutänderung
Bei Änderung der Fenstergröße oder der Schriftgröße SHALL der Reader die Seiten neu
berechnen und dabei die ungefähre Leseposition halten.

#### Scenario: Fenster verkleinern
- **WHEN** der Nutzer das Fenster im Seitenmodus verkleinert
- **THEN** wird der Text neu umbrochen und der Nutzer findet sich an derselben Textstelle wieder

#### Scenario: Schriftgröße ändern
- **WHEN** der Nutzer im Seitenmodus die Schrift vergrößert
- **THEN** werden die Seiten neu berechnet, ohne dass Text verloren geht

### Requirement: Umschaltbarer Lesemodus
Der Nutzer SHALL zwischen Scrollen und Seitenmodus wechseln können. Die zuletzt
gewählte Betriebsart SHALL sitzungsübergreifend gespeichert werden.

#### Scenario: Modus wechseln
- **WHEN** der Nutzer vom Scrollen in den Seitenmodus wechselt
- **THEN** zeigt der Reader die Seite, die der aktuellen Lesestelle entspricht

#### Scenario: Neustart
- **WHEN** der Nutzer die App neu startet und ein Buch öffnet
- **THEN** verwendet der Reader die zuletzt gewählte Betriebsart

### Requirement: Leseposition im Seitenmodus
Im Seitenmodus SHALL die Leseposition Kapitel, Seite und einen
modusübergreifenden Fortschrittswert umfassen, sodass Öffnen und Moduswechsel die
Lesestelle näherungsweise wiederherstellen.

#### Scenario: Seite wiederherstellen
- **WHEN** der Nutzer ein Buch im Seitenmodus erneut öffnet
- **THEN** erscheint dasselbe Kapitel auf der zuletzt gelesenen Seite

#### Scenario: Zurück zum Scrollen
- **WHEN** der Nutzer vom Seitenmodus in den Scrollmodus wechselt
- **THEN** scrollt die Ansicht näherungsweise zu der Textstelle der aktuellen Seite
