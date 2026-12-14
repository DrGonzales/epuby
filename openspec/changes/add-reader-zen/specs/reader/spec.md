# Spec Delta

## ADDED Requirements

### Requirement: Zen-Modus
Der Reader SHALL einen sitzungsbezogenen Zen-Modus anbieten, der die App-Leisten
und die Reader-Werkzeugleiste ausblendet und das Fenster in den Vollbildmodus
versetzt. Der Modus SHALL sich jederzeit über eine sichtbare Aktion und die
Escape-Taste verlassen lassen und dabei den vorherigen Fenster- und
Leisten-Zustand wiederherstellen.

#### Scenario: Zen-Modus aktivieren
- **WHEN** der Nutzer im Reader den Zen-Modus wählt
- **THEN** verschwinden App-Leisten und Werkzeugleiste, das Fenster wechselt in den Vollbildmodus und Kapitel, Leseposition und Lesedesign bleiben unverändert

#### Scenario: Zen-Modus verlassen
- **WHEN** der Nutzer im Zen-Modus Escape drückt oder die sichtbare Ausstiegs-Schaltfläche wählt
- **THEN** erscheinen die Leisten wieder, der vorherige Vollbildzustand wird wiederhergestellt und die Leseposition bleibt erhalten

#### Scenario: Weiterlesen im Zen-Modus
- **WHEN** der Nutzer im Zen-Modus scrollt
- **THEN** bleibt der Zen-Modus aktiv

#### Scenario: Neuer Reader-Aufruf
- **WHEN** der Nutzer den Reader nach dem Verlassen erneut öffnet
- **THEN** startet er im normalen Modus mit sichtbaren Leisten
