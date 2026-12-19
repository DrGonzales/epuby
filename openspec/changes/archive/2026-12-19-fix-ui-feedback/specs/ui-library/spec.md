# Spec Delta

## MODIFIED Requirements

### Requirement: Mehrfachauswahl
Die Bibliothek SHALL einen Auswahl-Modus mit Checkboxen an Kacheln/Zeilen und
einer Auswahl-Leiste (Anzahl + Aktionen: Exportieren, Bearbeiten, Löschen,
Auswahl aufheben) bieten. Die Auswahl bleibt bei Suche, Filter- und
Ansichtswechsel erhalten; „Alle auswählen“ bezieht sich auf die aktuell
angezeigten Bücher. Auswahländerungen SHALL unmittelbar sichtbar werden, ohne
die übrige Ansicht sichtbar zu flackern oder die angezeigten Bücher neu zu
sortieren.

#### Scenario: Zwei Bücher auswählen
- **WHEN** der Nutzer im Auswahl-Modus zwei Checkboxen aktiviert
- **THEN** zeigt die Auswahl-Leiste „2 ausgewählt“ und die Aktionen sind verfügbar

#### Scenario: Auswahl überlebt Filterwechsel
- **WHEN** Bücher ausgewählt sind und der Nutzer Suche/Filter ändert
- **THEN** bleiben die zuvor gewählten Bücher ausgewählt (auch wenn ausgeblendet)

#### Scenario: Auswahl aufheben
- **WHEN** der Nutzer „Auswahl aufheben“ klickt oder den Auswahl-Modus verlässt
- **THEN** ist die Auswahl leer und die Leiste verschwindet

#### Scenario: Einzelne Kachel umschalten
- **WHEN** der Nutzer im Auswahl-Modus eine Kachel oder Zeile anklickt
- **THEN** aktualisieren sich Auswahl-Leiste und betroffene Kachel unmittelbar, während die übrigen Kacheln unverändert dargestellt bleiben

### Requirement: Kontextmenü
Kacheln und Zeilen SHALL ein Rechtsklick-Menü bieten: Exportieren, Löschen (mit
Rückfrage), Metadaten bearbeiten, Internet-Suche nach Titel bzw. Autor. Ein
Rechtsklick SHALL die aktive Auswahl nicht verändern. Gehört das angeklickte
Buch zur Auswahl, wirken die Aktionen auf die gesamte Auswahl, sonst auf das
Einzelbuch; bei genau einem betroffenen Buch öffnet „Metadaten bearbeiten …“ die
Detailansicht. Die Internet-Suche öffnet den System-Browser mit einer
Suchanfrage.

#### Scenario: Rechtsklick auf ein einzelnes Buch
- **WHEN** der Nutzer ohne aktive Auswahl ein Buch rechtsklickt und „Exportieren …“ wählt
- **THEN** öffnet sich der Export-Dialog für dieses Buch

#### Scenario: Rechtsklick auf ein ausgewähltes Buch
- **WHEN** mehrere Bücher ausgewählt sind und der Nutzer eines davon rechtsklickt und „Löschen“ wählt
- **THEN** bleibt die Auswahl unverändert und es erscheint eine gemeinsame Rückfrage für alle ausgewählten Bücher

#### Scenario: Rechtsklick auf ein nicht ausgewähltes Buch
- **WHEN** mehrere Bücher ausgewählt sind und der Nutzer ein anderes Buch rechtsklickt
- **THEN** bleibt die Auswahl unverändert und die gewählte Aktion wirkt nur auf das angeklickte Buch

#### Scenario: Metadaten bearbeiten in der Mehrfachauswahl
- **WHEN** mehrere Bücher ausgewählt sind und der Nutzer eines davon rechtsklickt und „Metadaten bearbeiten …“ wählt
- **THEN** bleibt die Auswahl unverändert und der Dialog „Metadaten bearbeiten“ öffnet sich für alle ausgewählten Bücher

#### Scenario: Metadaten bearbeiten für ein Einzelbuch
- **WHEN** genau ein Buch betroffen ist und der Nutzer im Kontextmenü „Metadaten bearbeiten …“ wählt
- **THEN** öffnet sich die Detailansicht dieses Buchs

#### Scenario: Internet-Suche
- **WHEN** der Nutzer „Internet-Suche: Titel“ wählt
- **THEN** öffnet sich der System-Browser mit einer Suche nach dem Buchtitel
