# window-state Specification

## Purpose

Die Desktop-App merkt sich die zuletzt verwendete Fenstergröße über Sitzungen
hinweg und startet auch bei fehlenden oder ungültigen Werten in einer nutzbaren
Standardgröße.

## Requirements

### Requirement: Fenstergröße merken und wiederherstellen
Die App SHALL die zuletzt eingestellte Breite und Höhe des Hauptfensters
speichern, sobald der Nutzer die Fenstergröße ändert, und beim nächsten Start
vor dem ersten Anzeigen wieder anwenden. Ohne gültigen gespeicherten Wert SHALL
die Standardgröße 1280×860 gelten. Minimiert-, Vollbild- und Zen-Zustände SHALL
nicht als Zielgröße gespeichert werden.

#### Scenario: Fenstergröße ändern und neu starten
- **WHEN** der Nutzer die Fenstergröße auf 1400×900 ändert und die App beendet
- **THEN** startet die App beim nächsten Start mit 1400×900

#### Scenario: Erststart ohne gespeicherte Größe
- **WHEN** die App ohne gespeicherte Fenstergröße startet
- **THEN** öffnet sich das Fenster mit 1280×860

#### Scenario: Vollbild oder Zen nicht als Größe speichern
- **WHEN** der Nutzer zuvor 1200×800 eingestellt hat und die App im Zen- oder Vollbildmodus verlässt
- **THEN** bleibt 1200×800 als gespeicherte Fenstergröße erhalten

### Requirement: Mindestgröße und ungültige Werte
Die beim Start angewendete Fenstergröße SHALL mindestens 960×620 betragen.
Nicht lesbare, fehlende oder nicht positive gespeicherte Werte SHALL auf die
Standardgröße zurückfallen.

#### Scenario: Gespeicherte Größe unter dem Mindestmaß
- **WHEN** die gespeicherte Fenstergröße 500×300 beträgt
- **THEN** startet das Fenster mit mindestens 960×620

#### Scenario: Ungültiger gespeicherter Wert
- **WHEN** ein gespeicherter Größenwert leer oder keine positive Zahl ist
- **THEN** startet das Fenster mit 1280×860
