# Spec Delta

## MODIFIED Requirements

### Requirement: Kapitel- und Zen-Tastenkürzel im Reader

Der Reader SHALL `Alt+Links`/`Alt+Rechts` für vorheriges/nächstes Kapitel sowie
`F11` für Zen-Modus ein/aus (beenden mit `Esc`) unterstützen. `Bild auf`,
`Bild ab`, `Leertaste`, `Pfeil hoch` und `Pfeil runter` SHALL eine Seite
weiter/rückwärts blättern (über Kapitelgrenzen hinweg) und SHALL die Position
speichern.

#### Scenario: Kapitel blättern
- **WHEN** der Reader geöffnet ist und der Nutzer `Alt+Rechts` bzw. `Alt+Links` drückt
- **THEN** wechselt der Reader zum nächsten bzw. vorherigen Kapitel (erste Seite) und speichert die Position; am ersten/letzten Kapitel bleibt er ohne Fehler stehen

#### Scenario: Scrollen bleibt nativ
- **WHEN** der Nutzer mit Mausrad oder Touch in der Lesefläche scrollt
- **THEN** bleibt der Scrollvorgang nativ möglich, endet auf der nächsten Seitenkante und aktualisiert die Seitenzahl

#### Scenario: Seite blättern per Tastatur
- **WHEN** der Nutzer `Bild ab`, `Leertaste` oder `Pfeil runter` drückt
- **THEN** erscheint die nächste Seite, bei Bedarf im nächsten Kapitel, und die Position wird gespeichert; `Bild auf` und `Pfeil hoch` blättern entsprechend zurück

#### Scenario: Zen per Tastatur
- **WHEN** der Nutzer `F11` drückt
- **THEN** wechselt der Zen-Modus (Leisten aus, Vollbild) ein bzw. aus; `Esc` beendet den Zen-Modus
