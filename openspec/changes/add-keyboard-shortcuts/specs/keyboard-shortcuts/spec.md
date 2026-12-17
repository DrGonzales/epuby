# Spec Delta

## ADDED Requirements

### Requirement: Kapitel- und Zen-Tastenkürzel im Reader

Der Reader SHALL `Alt+Links`/`Alt+Rechts` für vorheriges/nächstes Kapitel sowie
`F11` für Zen-Modus ein/aus (beenden mit `Esc`) unterstützen. Natives Scrollen
(`PageUp`, `PageDown`, `Leertaste`, Pfeil hoch/runter) SHALL unverändert bleiben
und keinen Kapitelwechsel auslösen.

#### Scenario: Kapitel blättern
- **WHEN** der Reader geöffnet ist und der Nutzer `Alt+Rechts` bzw. `Alt+Links` drückt
- **THEN** wechselt der Reader zum nächsten bzw. vorherigen Kapitel und speichert die Position; am ersten/letzten Kapitel bleibt er ohne Fehler stehen

#### Scenario: Zen per Tastatur
- **WHEN** der Nutzer `F11` drückt
- **THEN** wechselt der Zen-Modus (Leisten aus, Vollbild) ein bzw. aus; `Esc` beendet den Zen-Modus

#### Scenario: Scrollen bleibt nativ
- **WHEN** der Nutzer `PageDown` oder die Leertaste drückt
- **THEN** scrollt der Reader nur innerhalb des Kapitels und wechselt nicht das Kapitel

### Requirement: Darstellungs-Tastenkürzel im Reader

Der Reader SHALL `Strg+Plus`/`Strg+Minus` für Schrift größer/kleiner,
`Strg+Links`/`Strg+Rechts` für schmalere/breitere Lesebreite,
`Strg+1`/`Strg+2`/`Strg+3` für Hell/Sepia/Dunkel und `Alt+Hoch`/`Alt+Runter`
für wärmere/kältere Farbtemperatur unterstützen. Werte SHALL in ihren Grenzen
bleiben und gespeichert werden.

#### Scenario: Schrift, Breite, Farbschema und Temperatur
- **WHEN** der Nutzer `Strg+Plus`, `Strg+Rechts`, `Strg+2` oder `Alt+Hoch` drückt
- **THEN** wird die Schrift größer, die Lesebreite breiter, das Farbschema auf Sepia gesetzt bzw. die Temperatur wärmer; die Werte bleiben in ihren Grenzen (Schrift 12–28 px, Breite 480–900 px, Temperatur −1…+1) und werden gespeichert

### Requirement: Suche und Auswahl per Tastatur in der Bibliothek

Die Bibliothek SHALL `Strg+F` (Suche fokussieren), `Strg+Shift+A`
(Auswahl-Modus umschalten), `Strg+A` (Auswahl-Modus aktivieren und alle
sichtbaren Bücher wählen) und `Esc` (Auswahl leeren, Auswahl-Modus verlassen)
unterstützen.

#### Scenario: Suche fokussieren
- **WHEN** der Nutzer `Strg+F` drückt
- **THEN** erhält das Suchfeld den Fokus

#### Scenario: Auswahl per Tastatur
- **WHEN** der Nutzer `Strg+A` drückt
- **THEN** ist der Auswahl-Modus aktiv und alle sichtbaren Bücher sind ausgewählt; `Esc` leert die Auswahl und verlässt den Auswahl-Modus

### Requirement: Aktionen der Auswahl per Tastatur

Die Bibliothek SHALL `Strg+I` (Import starten), `Strg+E` (Auswahl exportieren),
`Entf`/`Backspace` (Auswahl löschen mit Rückfrage), `Enter` (Detail bei genau
einem ausgewählten Buch) und `Strg+Shift+L` (Raster/Liste umschalten)
unterstützen.

#### Scenario: Import per Tastatur
- **WHEN** der Nutzer `Strg+I` drückt
- **THEN** startet der Import-Dialog für einen EPUB-Ordner

#### Scenario: Export und Löschen der Auswahl
- **WHEN** mindestens ein Buch ausgewählt ist und der Nutzer `Strg+E` bzw. `Entf` drückt
- **THEN** startet der Export-Dialog für die Auswahl bzw. erscheint die Lösch-Rückfrage wie beim Klick auf die Schaltfläche; bei leerer Auswahl passiert nichts

#### Scenario: Detail und Ansichtswechsel
- **WHEN** genau ein Buch ausgewählt ist und `Enter` gedrückt wird bzw. `Strg+Shift+L` gedrückt wird
- **THEN** öffnet sich die Detailansicht des Buchs bzw. wechselt die Ansicht zwischen Raster und Liste; bei null oder mehreren ausgewählten Büchern öffnet `Enter` nichts

### Requirement: Kontextschutz für Tastenkürzel

Tastenkürzel SHALL nicht ausgelöst werden, solange ein modaler Dialog
(`AlertDialog`) offen ist; Snackbars SHALL keine Kürzel blockieren. Solange
das Suchfeld den Fokus hat, SHALL die App Tastendrücke nicht abfangen
(insbesondere nicht `Strg+A`, `Entf`/`Backspace` oder `Esc`), ausgenommen
`Strg+F` und die Hilfe. Kürzel ohne erfüllte Vorbedingung (leere Auswahl,
erstes/letztes Kapitel) SHALL folgenlos bleiben.

#### Scenario: Dialog offen
- **WHEN** ein Bestätigungsdialog geöffnet ist und der Nutzer `Entf` oder `Strg+I` drückt
- **THEN** löst das keine Aktion in der Bibliothek aus

#### Scenario: Snackbar blockiert nicht
- **WHEN** eine Snackbar sichtbar ist und der Nutzer `Strg+F` drückt
- **THEN** erhält die Suche den Fokus

#### Scenario: Eingabe im Suchfeld
- **WHEN** das Suchfeld fokussiert ist und der Nutzer `Strg+A` oder `Entf` drückt
- **THEN** wirkt die Taste nur auf den Text im Feld (Text markieren/löschen), nicht auf die Bücherauswahl

#### Scenario: Fehlende Vorbedingung
- **WHEN** keine Bücher ausgewählt sind und der Nutzer `Strg+E`, `Entf` oder `Enter` drückt
- **THEN** öffnet sich kein Dialog und es wird nichts exportiert oder gelöscht

### Requirement: Auffindbarkeit der Tastenkürzel

Die App SHALL mit `F1` einen Dialog „Tastenkürzel“ öffnen, der alle Kürzel für
Bibliothek und Reader tabellarisch zeigt und sich mit „Schließen“ schließen
lässt. Ein Tastatur-Button in der AppBar mit Tooltip „Tastenkürzel (F1)“ SHALL
denselben Dialog öffnen; Tooltips der zugehörigen Schaltflächen SHALL ihre
Kürzel nennen. `F1` SHALL in Bibliothek und Reader funktionieren.

#### Scenario: F1 öffnet Hilfe
- **WHEN** der Nutzer in der Bibliothek oder im Reader `F1` drückt und kein Dialog offen ist
- **THEN** erscheint der Dialog „Tastenkürzel“ mit den Abschnitten Bibliothek und Reader

#### Scenario: Hilfe schließen
- **WHEN** der Nutzer im Hilfe-Dialog „Schließen“ klickt
- **THEN** schließt sich der Dialog und die Bibliothek bzw. der Reader bleibt unverändert

#### Scenario: Tooltips nennen Kürzel
- **WHEN** der Nutzer den Mauszeiger über die Import-Schaltfläche oder einen Kapitel-Button hält
- **THEN** nennt der Tooltip das zugehörige Kürzel (`Strg+I` bzw. `Alt+Links`/`Alt+Rechts`)
