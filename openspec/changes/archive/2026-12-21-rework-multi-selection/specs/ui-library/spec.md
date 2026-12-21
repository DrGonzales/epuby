# Spec Delta

## MODIFIED Requirements

### Requirement: Mehrfachauswahl
Die Bibliothek SHALL eine Mehrfachauswahl ohne Auswahl-Modus und ohne Checkboxen
bieten: Ausgewählte Kacheln/Zeilen sind ausschließlich durch eine Umrandung
gekennzeichnet; die Filter-Toolbar bleibt sichtbar, und eine Auswahl-Leiste
(Anzahl, Exportieren, Bearbeiten, Löschen, Alle sichtbaren, Aufheben) erscheint
darunter, sobald Bücher ausgewählt sind. Die Auswahl bleibt bei Suche, Filter-
und Ansichtswechsel erhalten; Änderungen werden unmittelbar ohne Flackern oder
Neusortierung sichtbar.

#### Scenario: Zwei Bücher auswählen
- **WHEN** der Nutzer zwei Bücher auswählt
- **THEN** bleibt die Filter-Toolbar sichtbar, erscheint darunter die Auswahl-Leiste mit „2 ausgewählt“, sind Exportieren, Bearbeiten und Löschen verfügbar und tragen die ausgewählten Kacheln/Zeilen eine Umrandung

#### Scenario: Auswahl überlebt Filterwechsel
- **WHEN** Bücher ausgewählt sind und der Nutzer Suche/Filter ändert
- **THEN** bleiben die zuvor gewählten Bücher ausgewählt (auch wenn ausgeblendet)

#### Scenario: Auswahl aufheben
- **WHEN** der Nutzer „Aufheben“ klickt, `Esc` drückt oder die letzte Auswahl abwählt
- **THEN** ist die Auswahl leer und die Auswahl-Leiste verschwindet, während die Filter-Toolbar sichtbar bleibt

#### Scenario: Einzelne Kachel umschalten
- **WHEN** der Nutzer die Auswahl einer Kachel oder Zeile per Mausgeste ändert
- **THEN** aktualisieren sich unmittelbar nur die betroffene Kachel/Zeile, die Auswahl-Leiste und bei Bedarf der Anker, während die übrigen Kacheln/Zeilen unverändert dargestellt und nicht neu sortiert werden

## ADDED Requirements

### Requirement: Auswahlanzeige ohne Auswahl-Modus
Die Bibliothek SHALL ausgewählte Bücher ausschließlich durch eine Umrandung an
Kacheln/Zeilen kennzeichnen; Checkboxen und ein Umschalter für einen
Auswahl-Modus SHALL es nicht geben. Die Filter-Toolbar bleibt stets sichtbar;
die Auswahl-Leiste erscheint zusätzlich darunter, sobald mindestens ein Buch
ausgewählt ist.

#### Scenario: Nur Umrandung statt Checkboxen
- **WHEN** ein Buch ausgewählt oder abgewählt wird
- **THEN** zeigt die Kachel/Zeile eine Umrandung bzw. keine Umrandung, und es erscheinen keine Checkboxen und kein Auswahl-Modus-Umschalter

#### Scenario: Auswahl-Leiste unter der Toolbar
- **WHEN** mindestens ein Buch ausgewählt ist
- **THEN** bleibt die Filter-Toolbar sichtbar und die Auswahl-Leiste wird zusätzlich darunter angezeigt

#### Scenario: Leere Auswahl blendet nur die Leiste aus
- **WHEN** kein Buch ausgewählt ist
- **THEN** ist die Auswahl-Leiste ausgeblendet und die Filter-Toolbar weiterhin sichtbar

### Requirement: Auswahlgesten mit der Maus
Kacheln und Zeilen SHALL eine direkte Maus-Mehrfachauswahl unterstützen:
Einfachklick wählt nur das angeklickte Buch aus und setzt den Anker;
`Strg+Klick` schaltet das angeklickte Buch in der Auswahl um und setzt den
Anker; `Shift+Klick` wählt den Bereich vom Anker bis zum angeklickten Buch in
der aktuell sichtbaren Reihenfolge und ersetzt die bisherige Auswahl. Fehlt der
Anker im sichtbaren Bestand, wählt `Shift+Klick` nur das angeklickte Buch. Ein
Rechtsklick SHALL die Auswahl nicht verändern.

#### Scenario: Einfachklick wählt nur dieses Buch
- **WHEN** mehrere Bücher ausgewählt sind und der Nutzer ein anderes Buch einfach anklickt
- **THEN** ist anschließend nur dieses Buch ausgewählt und der Anker liegt auf ihm

#### Scenario: Strg+Klick erweitert und reduziert die Auswahl
- **WHEN** der Nutzer bei gedrückter Strg-Taste ein nicht ausgewähltes Buch anklickt und danach bei weiterhin gedrückter Strg-Taste ein ausgewähltes Buch anklickt
- **THEN** kommt das erste Buch zur Auswahl hinzu, wird das zweite aus der Auswahl entfernt und liegt der Anker jeweils auf dem zuletzt angeklickten Buch

#### Scenario: Shift+Klick wählt den Bereich vom Anker
- **WHEN** Bücher in der sichtbaren Reihenfolge angezeigt werden, der Nutzer ein Buch als Anker setzt und bei gedrückter Shift-Taste ein weiteres sichtbares Buch anklickt
- **THEN** enthält die Auswahl alle Bücher vom Anker bis zum angeklickten Buch einschließlich, und die bisherige Auswahl wird ersetzt

#### Scenario: Shift+Klick ohne sichtbaren Anker
- **WHEN** der Anker ausgeblendet oder nicht vorhanden ist und der Nutzer ein Buch mit gedrückter Shift-Taste anklickt
- **THEN** ist nur das angeklickte Buch ausgewählt

#### Scenario: Rechtsklick verändert die Auswahl nicht
- **WHEN** Bücher ausgewählt sind und der Nutzer eines davon oder ein anderes Buch rechtsklickt
- **THEN** bleibt die Auswahl unverändert und das Kontextmenü öffnet sich an der Zeigerposition

### Requirement: Doppelklick öffnet Detail-Editor
Ein Doppelklick auf eine Kachel oder Zeile SHALL den Detail-Editor des
angeklickten Buches öffnen. Der erste Klick darf das Buch unmittelbar
auswählen, ohne dass der Einzelklick auf das Ende eines Doppelklick-Fensters
wartet. Zwei schnelle Klicks auf verschiedene Bücher sowie Klicks mit Strg oder
Shift SHALL nicht als Doppelklick gelten.

#### Scenario: Doppelklick öffnet den Detail-Editor
- **WHEN** der Nutzer ohne gedrückte Strg-/Shift-Taste zweimal schnell auf dieselbe Kachel oder Zeile klickt
- **THEN** öffnet sich der Detail-Editor dieses Buches

#### Scenario: Einzelklick bleibt unmittelbar
- **WHEN** der Nutzer ein Buch einfach anklickt
- **THEN** ändert sich die Auswahl sofort, ohne auf ein mögliches zweites Klick-Ereignis zu warten

#### Scenario: Schnelle Klicks auf verschiedene Bücher
- **WHEN** der Nutzer innerhalb des Doppelklick-Fensters zwei verschiedene Bücher anklickt
- **THEN** gelten beide Klicks als Einzelklicks und es öffnet sich kein Detail-Editor

#### Scenario: Klicks mit Modifier öffnen keinen Detail-Editor
- **WHEN** der Nutzer bei gedrückter Strg- oder Shift-Taste zweimal auf dasselbe Buch klickt
- **THEN** wirken die Klicks nur gemäß der Auswahlgeste und es öffnet sich kein Detail-Editor
