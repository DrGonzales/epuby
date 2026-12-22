# Spec Delta

## ADDED Requirements

### Requirement: Reaktionsschnelle Bibliothek bei großem Bestand
Die Bibliothek SHALL auch bei rund 1.000 Büchern auf Suche, Filterwechsel,
Sammlungsänderungen und Sammelauswahl ohne spürbare Blockade reagieren. Bei
einem Refresh SHALL sie unveränderte Kacheln samt Kontextmenü wiederverwenden
und nur neue oder geänderte Bücher neu aufbauen. Mehrere gleichzeitig geänderte
Auswahlumrandungen SHALL in einem gebündelten UI-Update erscheinen; für das
Pruning der Auswahl SHALL nur der ausgewählte bzw. verankerte ID-Bereich
abgefragt werden.

#### Scenario: Suche und Zurücksetzen bei großem Bestand
- **WHEN** die Bibliothek rund 1.000 Bücher enthält und der Nutzer eine Suche eingibt und wieder leert
- **THEN** bleiben bereits dargestellte Kacheln und Kontextmenüs erhalten und die Ansicht aktualisiert sich ohne vollständigen Neuaufbau aller Kacheln

#### Scenario: Geänderte Metadaten
- **WHEN** ein Buch umbenannt wird und die Bibliothek danach aktualisiert wird
- **THEN** wird nur die Kachel dieses Buchs neu aufgebaut, während die übrigen Kacheln unverändert weiterverwendet werden

#### Scenario: Alle sichtbaren auswählen
- **WHEN** der Nutzer bei rund 1.000 sichtbaren Büchern „Alle sichtbaren“ wählt oder die Auswahl aufhebt
- **THEN** erscheinen alle Umrandungen in einem gebündelten Raster-Update statt in einer Einzelaktualisierung je Kachel

#### Scenario: Auswahl-Pruning nach Löschung
- **WHEN** ein ausgewähltes Buch außerhalb der Ansicht aus der DB entfernt und die Bibliothek aktualisiert wird
- **THEN** verschwindet nur dieses Buch aus Auswahl und Anker, ohne dass alle Bücher geladen werden
