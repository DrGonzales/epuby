# keyboard-shortcuts Specification

## Purpose

Tastenkürzel ermöglichen die schnelle Bedienung von Bibliothek, Detail-Dialog
und Reader – mit Kontextschutz und auffindbarer Hilfe.

## Requirements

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
Die Bibliothek SHALL `Strg+F` (Suche fokussieren), `Strg+A` (alle sichtbaren
Bücher direkt auswählen) und `Esc` (Auswahl leeren) unterstützen;
`Strg+Shift+A` SHALL keine Funktion mehr haben.

#### Scenario: Suche fokussieren
- **WHEN** der Nutzer `Strg+F` drückt
- **THEN** erhält das Suchfeld den Fokus

#### Scenario: Auswahl per Tastatur
- **WHEN** der Nutzer `Strg+A` drückt
- **THEN** sind alle sichtbaren Bücher direkt ausgewählt, erscheint die Auswahl-Leiste ohne Auswahl-Modus und hebt `Esc` die Auswahl wieder auf

### Requirement: Aktionen der Auswahl per Tastatur

Die Bibliothek SHALL `Strg+I` (Import starten), `Strg+E` (Auswahl exportieren),
`Entf`/`Backspace` (Auswahl löschen mit Rückfrage) und `Enter` (Detail bei genau
einem ausgewählten Buch) unterstützen; `Strg+Shift+L` SHALL keine Funktion mehr
haben.

#### Scenario: Import per Tastatur
- **WHEN** der Nutzer `Strg+I` drückt
- **THEN** startet der Import-Dialog für einen EPUB-Ordner

#### Scenario: Export und Löschen der Auswahl
- **WHEN** mindestens ein Buch ausgewählt ist und der Nutzer `Strg+E` bzw. `Entf` drückt
- **THEN** startet der Export-Dialog für die Auswahl bzw. erscheint die Lösch-Rückfrage wie beim Klick auf die Schaltfläche; bei leerer Auswahl passiert nichts

#### Scenario: Detail per Tastatur
- **WHEN** genau ein Buch ausgewählt ist und `Enter` gedrückt wird
- **THEN** öffnet sich die Detailansicht des Buchs; bei null oder mehreren ausgewählten Büchern öffnet `Enter` nichts

#### Scenario: Strg+Shift+L ist wirkungslos
- **WHEN** der Nutzer in der Bibliothek `Strg+Shift+L` drückt
- **THEN** bleibt die Rasteransicht unverändert und es gibt keine Listenansicht

### Requirement: Speichern im Detail-Dialog

Der Detail-Dialog SHALL `Strg+S` unterstützen und damit die Metadaten über
denselben Weg wie der „Speichern“-Button sichern, den Dialog schließen und die
Bibliothek aktualisieren. Der Tooltip des „Speichern“-Buttons SHALL `Strg+S`
nennen. Liegt eine Rückfrage oder ein anderer Dialog über dem Detail-Dialog,
SHALL `Strg+S` nichts auslösen.

#### Scenario: Speichern per Tastatur
- **WHEN** der Detail-Dialog geöffnet ist, der Nutzer Metadaten ändert und `Strg+S` drückt
- **THEN** werden die Änderungen wie per „Speichern“ gespeichert, der Dialog schließt und die Bibliothek zeigt den neuen Stand

#### Scenario: Rückfrage blockiert Speichern
- **WHEN** über dem Detail-Dialog die Lösch-Rückfrage geöffnet ist und der Nutzer `Strg+S` drückt
- **THEN** wird nichts gespeichert und die Rückfrage bleibt offen

#### Scenario: Kein Detail-Dialog
- **WHEN** kein Detail-Dialog geöffnet ist und der Nutzer in der Bibliothek `Strg+S` drückt
- **THEN** löst das keine Aktion aus

### Requirement: Dialoge mit Esc schließen
Die App SHALL einen offenen modalen Dialog mit `Esc` auf demselben Weg wie
„Abbrechen“/„Schließen“ schließen, ohne Änderungen zu übernehmen. Bei
verschachtelten Dialogen SHALL `Esc` nur den obersten schließen. Snackbars
SHALL nicht als Dialog gelten; der Import-Fortschrittsdialog SHALL von `Esc`
ausgenommen sein.

#### Scenario: Dialog schließen
- **WHEN** ein modaler Dialog geöffnet ist und der Nutzer `Esc` drückt
- **THEN** wird der Dialog geschlossen und keine seiner Änderungen übernommen

#### Scenario: Verschachtelte Dialoge
- **WHEN** über dem Detail-Dialog eine Lösch-Rückfrage geöffnet ist und der Nutzer `Esc` drückt
- **THEN** wird nur die Rückfrage geschlossen, der Detail-Dialog bleibt offen; ein erneutes `Esc` schließt den Detail-Dialog

#### Scenario: Nach Detail-Schließen wieder Bibliothekskürzel
- **WHEN** der Detail-Dialog mit `Esc` geschlossen wurde
- **THEN** reagieren die Tastenkürzel der Bibliothek wieder auf Eingaben

#### Scenario: Reader mit offenem Dialog
- **WHEN** im Reader ein Dialog geöffnet ist und der Nutzer `Esc` drückt
- **THEN** wird nur der Dialog geschlossen und der Reader bleibt im bisherigen Zustand

#### Scenario: Import-Fortschritt bleibt offen
- **WHEN** der Fortschrittsdialog eines laufenden Imports angezeigt wird und der Nutzer `Esc` drückt
- **THEN** bleibt der Fortschrittsdialog offen und der Import läuft weiter

#### Scenario: Snackbar zählt nicht als Dialog
- **WHEN** nur eine Snackbar sichtbar ist und der Nutzer in der Bibliothek mit Auswahl `Esc` drückt
- **THEN** wird die Auswahl wie gewohnt aufgehoben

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

### Requirement: Auffindbarkeit der Tastenkürzel

Die App SHALL mit `F1` einen Dialog „Tastenkürzel“ öffnen, der alle Kürzel für
Bibliothek, Detail-Dialog und Reader einschließlich `Esc` zum Schließen von
Dialogen tabellarisch zeigt und sich mit „Schließen“ schließen lässt. Ein
Tastatur-Button in der AppBar mit Tooltip „Tastenkürzel (F1)“ SHALL denselben
Dialog öffnen; Tooltips der zugehörigen Schaltflächen SHALL ihre Kürzel nennen.
`F1` SHALL in Bibliothek und Reader funktionieren.

#### Scenario: F1 öffnet Hilfe
- **WHEN** der Nutzer in der Bibliothek oder im Reader `F1` drückt und kein Dialog offen ist
- **THEN** erscheint der Dialog „Tastenkürzel“ mit den Abschnitten Bibliothek und Reader

#### Scenario: Hilfe schließen
- **WHEN** der Nutzer im Hilfe-Dialog „Schließen“ klickt
- **THEN** schließt sich der Dialog und die Bibliothek bzw. der Reader bleibt unverändert

#### Scenario: Tooltips nennen Kürzel
- **WHEN** der Nutzer den Mauszeiger über die Import-Schaltfläche oder einen Kapitel-Button hält
- **THEN** nennt der Tooltip das zugehörige Kürzel (`Strg+I` bzw. `Alt+Links`/`Alt+Rechts`)

#### Scenario: Hilfe nennt Esc für Dialoge
- **WHEN** der Hilfe-Dialog geöffnet ist
- **THEN** enthält die Tabelle `Esc` mit dem Hinweis, dass offene Dialoge geschlossen werden

### Requirement: Entfallener Auswahl-Modus-Kurzbefehl
`Strg+Shift+A` SHALL in der Bibliothek keine Aktion mehr auslösen; die aktive
Auswahl bleibt dabei unverändert.

#### Scenario: Strg+Shift+A ist wirkungslos
- **WHEN** der Nutzer in der Bibliothek `Strg+Shift+A` drückt
- **THEN** ändert sich die Auswahl nicht und es erscheint kein Auswahl-Modus
