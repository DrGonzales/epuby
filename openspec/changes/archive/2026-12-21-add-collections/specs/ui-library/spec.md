# Spec Delta

## MODIFIED Requirements

### Requirement: Kontextmenü
Kacheln SHALL ein Rechtsklick-Menü bieten: Exportieren, Löschen (mit Rückfrage),
Metadaten bearbeiten, Zu Sammlung hinzufügen und Internet-Suche nach Titel bzw.
Autor. Ein Rechtsklick SHALL die aktive Auswahl nicht verändern. Gehört das
angeklickte Buch zur Auswahl, wirken die Aktionen auf die gesamte Auswahl, sonst
auf das Einzelbuch; bei genau einem betroffenen Buch öffnet „Metadaten bearbeiten
…“ die Detailansicht. Die Internet-Suche öffnet den System-Browser mit einer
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

#### Scenario: Zu Sammlung hinzufügen in der Mehrfachauswahl
- **WHEN** mehrere Bücher ausgewählt sind und der Nutzer eines davon rechtsklickt und „Zu Sammlung hinzufügen …“ wählt
- **THEN** bleibt die Auswahl unverändert und der Dialog ordnet die gewählte Sammlung allen ausgewählten Büchern zu bzw. entfernt sie
