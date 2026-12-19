# Spec Delta

## ADDED Requirements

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
- **WHEN** nur eine Snackbar sichtbar ist und der Nutzer im Auswahlmodus `Esc` drückt
- **THEN** wird der Auswahlmodus wie gewohnt verlassen

## MODIFIED Requirements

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
