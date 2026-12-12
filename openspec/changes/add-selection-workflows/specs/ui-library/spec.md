# Spec Delta: ui-library

## ADDED Requirements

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
