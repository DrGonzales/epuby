# Spec Delta

## MODIFIED Requirements

### Requirement: Lesefarbschema
Der Reader SHALL unabhängig vom App-Theme die Lesefarbschemata Hell, Sepia und
Dunkel anbieten. Ohne gespeichertes Leseschema SHALL er beim Öffnen das aktuelle
App-Theme der Verwaltung übernehmen (Dunkel → Dunkel, Hell → Hell); ein
gespeichertes Leseschema SHALL Vorrang haben. Zusätzlich SHALL sich die
Hintergrundtemperatur zwischen kalt und warm einstellen lassen; Text und
Hintergrund SHALL in jeder Einstellung lesbar bleiben.

#### Scenario: Erststart im dunklen App-Theme
- **WHEN** der Reader ohne gespeichertes Leseschema geöffnet wird, während die Verwaltung im dunklen Theme ist
- **THEN** startet der Reader im Leseschema Dunkel mit dunkler Lesefläche und heller Schrift

#### Scenario: Erststart im hellen App-Theme
- **WHEN** der Reader ohne gespeichertes Leseschema geöffnet wird, während die Verwaltung im hellen Theme ist
- **THEN** startet der Reader im Leseschema Hell

#### Scenario: Gespeichertes Leseschema hat Vorrang
- **WHEN** der Nutzer zuvor Sepia gewählt hat und die Verwaltung im dunklen Theme ist
- **THEN** startet der Reader im Leseschema Sepia

#### Scenario: Farbschema wechseln
- **WHEN** der Nutzer ein anderes Lesefarbschema wählt
- **THEN** ändert sich die Lesefläche sofort, während das App-Theme unverändert bleibt

#### Scenario: Temperatur ändern
- **WHEN** der Nutzer die Hintergrundtemperatur verstellt
- **THEN** passt sich der Hintergrundton an und der Text bleibt ausreichend kontrastreich
