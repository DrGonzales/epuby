# Spec Delta

## MODIFIED Requirements

### Requirement: Suche und Auswahl per Tastatur in der Bibliothek
Die Bibliothek SHALL `Strg+F` (Suche fokussieren), `Strg+A` (alle sichtbaren
Bücher direkt auswählen) und `Esc` (Auswahl leeren) unterstützen;
`Strg+Shift+A` SHALL keine Funktion mehr haben.

#### Scenario: Suche fokussieren
- **WHEN** der Nutzer `Strg+F` drückt
- **THEN** erhält das Suchfeld den Fokus

#### Scenario: Auswahl per Tastatur
- **WHEN** der Nutzer `Strg+A` drückt
- **THEN** sind alle sichtbaren Bücher direkt ausgewählt, erscheint die Auswahl-Leiste ohne Auswahl-Modus und hebt `Esc` die Auswahl wieder auf

### Requirement: Kontextschutz für Tastenkürzel
Tastenkürzel SHALL bei offenem modalem Dialog ruhen; dialogeigene Kürzel (wie
`Strg+S` im Detail-Dialog) SHALL nur für den obersten Dialog gelten. `Esc` SHALL
den obersten modalen Dialog schließen (siehe Dialoge mit `Esc` schließen).
Snackbars SHALL keine Kürzel blockieren. Bei fokussiertem Suchfeld SHALL die App
nur `Strg+F` und die Hilfe behandeln. Kürzel ohne erfüllte Vorbedingung SHALL
folgenlos bleiben.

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

#### Scenario: Snackbar zählt nicht als Dialog
- **WHEN** nur eine Snackbar sichtbar ist und der Nutzer bei aktiver Auswahl in der Bibliothek `Esc` drückt
- **THEN** wird die Auswahl aufgehoben

## ADDED Requirements

### Requirement: Entfallener Auswahl-Modus-Kurzbefehl
`Strg+Shift+A` SHALL in der Bibliothek keine Aktion mehr auslösen; die aktive
Auswahl bleibt dabei unverändert.

#### Scenario: Strg+Shift+A ist wirkungslos
- **WHEN** der Nutzer in der Bibliothek `Strg+Shift+A` drückt
- **THEN** ändert sich die Auswahl nicht und es erscheint kein Auswahl-Modus
