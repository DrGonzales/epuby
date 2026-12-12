# Spec Delta: metadata-edit

## ADDED Requirements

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
