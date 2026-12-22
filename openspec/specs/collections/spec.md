# collections Specification

## Purpose

Benannte Sammlungen ordnen Bücher unabhängig von Tags und Serie in frei wählbare
Zusammenstellungen ein; die Zuordnungen werden dauerhaft in der lokalen Datenbank
gespeichert.

## Requirements

### Requirement: Benannte Sammlungen verwalten
Die App SHALL benannte Sammlungen dauerhaft in der lokalen Datenbank verwalten.
Namen SHALL getrimmt, nicht leer und ohne Rücksicht auf Groß-/Kleinschreibung
eindeutig sein; die Anzeige erfolgt alphabetisch. Sammlungen SHALL unabhängig von
Tags, Serie und EPUB-Metadaten sein; Änderungen an Sammlungen SHALL EPUB-Dateien
nicht verändern.

#### Scenario: Sammlung anlegen
- **WHEN** der Nutzer eine Sammlung „ Urlaub “ anlegt
- **THEN** existiert die Sammlung mit dem Namen „Urlaub“, erscheint sortiert in der Sammlungsliste und bleibt nach einem Neustart erhalten

#### Scenario: Leerer oder doppelter Name
- **WHEN** der Nutzer einen leeren Namen oder „urlaub“ bei bereits vorhandenem „Urlaub“ anlegt
- **THEN** wird der Name abgelehnt, erscheint eine Rückmeldung und die bestehenden Sammlungen bleiben unverändert

#### Scenario: Sammlung umbenennen
- **WHEN** der Nutzer eine Sammlung mit zwei Büchern in „Sommer“ umbenennt
- **THEN** bleiben beide Zuordnungen erhalten und der neue Name ist überall sichtbar; ein bereits vergebener Name wird abgelehnt

#### Scenario: Sammlung löschen
- **WHEN** der Nutzer eine Sammlung mit zwei Büchern nach Bestätigung löscht
- **THEN** sind die Sammlung und ihre Zuordnungen entfernt, während beide Bücher samt Dateien, Tags und Serie erhalten bleiben

#### Scenario: Buch löschen entfernt nur Zuordnungen
- **WHEN** ein Buch gelöscht wird, das in zwei Sammlungen liegt
- **THEN** sind nur seine beiden Zuordnungen entfernt; beide Sammlungen und die übrigen Bücher bleiben erhalten

### Requirement: Zuordnung von Büchern
Die App SHALL Bücher Sammlungen viele-zu-viele zuordnen: Ein Buch kann mehreren
Sammlungen angehören, eine Sammlung beliebig viele Bücher enthalten. Doppelte
Zuordnungen SHALL folgenlos bleiben. Hinzufügen und Entfernen SHALL ausschließlich
die Datenbank ändern und die Bücher samt EPUB-Dateien unberührt lassen.

#### Scenario: Mehrere Bücher einer Sammlung hinzufügen
- **WHEN** der Nutzer drei betroffene Bücher einer Sammlung „Urlaub“ hinzufügt
- **THEN** gehören alle drei zur Sammlung und die Bücheranzahl der Sammlung steigt um die neu hinzugefügten Bücher

#### Scenario: Buch in mehreren Sammlungen
- **WHEN** ein Buch sowohl „Urlaub“ als auch „Lesekreis“ zugeordnet ist und aus „Urlaub“ entfernt wird
- **THEN** bleibt es in „Lesekreis“ und weiterhin in der Bibliothek

#### Scenario: Doppelte Zuordnung ist folgenlos
- **WHEN** ein bereits zugeordnetes Buch erneut derselben Sammlung hinzugefügt wird
- **THEN** entsteht keine doppelte Zuordnung und die Bücheranzahl bleibt gleich

#### Scenario: Entfernen aus einer Sammlung
- **WHEN** der Nutzer zwei Bücher aus einer Sammlung entfernt
- **THEN** sind nur diese beiden Zuordnungen entfernt und die Bücher bleiben in der Bibliothek

### Requirement: Zuordnung über das Kontextmenü
Die App SHALL im Rechtsklick-Menü einer Kachel „Zu Sammlung hinzufügen …“
anbieten. Der Dialog SHALL die vorhandenen Sammlungen mit dem Zuordnungsstatus
für den betroffenen Umfang zeigen: alle zugeordnet, teilweise zugeordnet oder
nicht zugeordnet, jeweils mit Hinzufügen-/Entfernen-Aktion. Der Umfang SHALL der
Auswahl entsprechen, wenn das angeklickte Buch zur Auswahl gehört, sonst dem
einzelnen Buch. Rechtsklick und Auswahl SHALL dabei unverändert bleiben.

#### Scenario: Zuordnung für die Mehrfachauswahl
- **WHEN** drei Bücher ausgewählt sind, der Nutzer eines davon rechtsklickt, „Zu Sammlung hinzufügen …“ wählt und „Urlaub“ hinzufügt
- **THEN** gehören alle drei Bücher zu „Urlaub“, die Auswahl bleibt unverändert und die Filterzähler sind aktualisiert

#### Scenario: Einzelbuch außerhalb der Auswahl
- **WHEN** zwei Bücher ausgewählt sind und der Nutzer ein anderes Buch rechtsklickt und einer Sammlung hinzufügt
- **THEN** wird nur das angeklickte Buch zugeordnet und die Auswahl der beiden Bücher bleibt unverändert

#### Scenario: Gemischte Zuordnung
- **WHEN** von drei betroffenen Büchern nur zwei einer Sammlung angehören
- **THEN** zeigt der Dialog „teilweise zugeordnet“; „Hinzufügen“ ordnet alle drei zu, „Entfernen“ entfernt die Zuordnung aller drei Bücher

#### Scenario: Keine Sammlungen vorhanden
- **WHEN** der Dialog ohne angelegte Sammlungen geöffnet wird
- **THEN** erscheint ein Hinweis auf „Sammlungen verwalten …“ und es werden keine Zuordnungen verändert

#### Scenario: Dialog abbrechen
- **WHEN** der Nutzer den Dialog ohne Aktion schließt
- **THEN** bleiben alle Zuordnungen unverändert

### Requirement: Sammlungen verwalten
Die Bibliothek SHALL über eine Schaltfläche „Sammlungen verwalten …“ einen Dialog
zum Anlegen, Umbenennen und Löschen von Sammlungen anbieten. Der Dialog SHALL je
Sammlung die Anzahl zugeordneter Bücher zeigen. Löschen SHALL erst nach einer
Bestätigung erfolgen, die nennt, dass nur Zuordnungen entfernt und keine Bücher
gelöscht werden. Nach Änderungen SHALL der Dialog aktualisiert werden.

#### Scenario: Verwaltungsdialog öffnen und anlegen
- **WHEN** der Nutzer „Sammlungen verwalten …“ öffnet, „Urlaub“ eingibt und anlegt
- **THEN** erscheint „Urlaub“ mit Bücheranzahl 0 in der Liste und bleibt nach erneutem Öffnen vorhanden

#### Scenario: Löschen bestätigen oder abbrechen
- **WHEN** der Nutzer eine Sammlung löscht und die Bestätigung bestätigt bzw. abbricht
- **THEN** ist die Sammlung samt Zuordnungen nur im bestätigten Fall entfernt; beim Abbruch bleibt alles unverändert und die Bücher bleiben in beiden Fällen erhalten

#### Scenario: Validierungsfehler im Dialog
- **WHEN** der Nutzer einen leeren oder bereits vergebenen Namen eingibt
- **THEN** erscheint eine Fehlermeldung und die Sammlungsliste bleibt unverändert

### Requirement: Sammlungen eines Buchs anzeigen
Der Detail-Dialog SHALL die Sammlungen des geöffneten Buchs schreibgeschützt
anzeigen; die Namen SHALL kommagetrennt erscheinen, ohne Zuordnungen „–“. Die
Anzeige SHALL den aktuellen Stand aus der Datenbank widerspiegeln.

#### Scenario: Buch in Sammlungen
- **WHEN** der Nutzer die Detailansicht eines Buchs in „Urlaub“ und „Lesekreis“ öffnet
- **THEN** zeigt die Detailansicht „Urlaub, Lesekreis“

#### Scenario: Buch ohne Sammlung
- **WHEN** der Nutzer die Detailansicht eines Buchs ohne Zuordnung öffnet
- **THEN** zeigt die Detailansicht „–“

### Requirement: Sammlung im Zuordnungsdialog anlegen
Der Zuordnungsdialog „Zu Sammlung hinzufügen …“ SHALL ein Eingabefeld
„Neue Sammlung“ mit der Aktion „Anlegen & hinzufügen“ anbieten. Eine neue
Sammlung SHALL denselben Namensregeln wie im Verwaltungsdialog folgen und die
betroffenen Bücher unmittelbar zugeordnet bekommen. Fehler SHALL inline
erscheinen, ohne den Dialog zu schließen oder bestehende Sammlungen zu ändern.
Anlegen und Zuordnen SHALL ausschließlich die Datenbank ändern; EPUB-Dateien
bleiben unverändert.

#### Scenario: Neue Sammlung aus der Auswahl anlegen
- **WHEN** drei Bücher ausgewählt sind und der Nutzer im Zuordnungsdialog „Urlaub“ eingibt und „Anlegen & hinzufügen“ wählt
- **THEN** existiert „Urlaub“ mit diesen drei Büchern, der Dialog zeigt „alle zugeordnet“ und die Toolbar-Zähler sind aktualisiert

#### Scenario: Leerer oder doppelter Name
- **WHEN** der Nutzer im Zuordnungsdialog einen leeren oder bereits vergebenen Namen eingibt
- **THEN** erscheint eine Fehlermeldung, es wird keine Sammlung angelegt und die vorhandenen Zuordnungen bleiben unverändert

#### Scenario: Erste Sammlung ohne Bestand anlegen
- **WHEN** der Dialog ohne vorhandene Sammlungen geöffnet und ein gültiger Name eingegeben wird
- **THEN** ersetzt die neue Sammlungszeile den Leerhinweis und die betroffenen Bücher sind zugeordnet

#### Scenario: Weitere Sammlung bei geöffnetem Dialog
- **WHEN** der Nutzer bei geöffnetem Zuordnungsdialog eine zweite Sammlung anlegt
- **THEN** erscheint sie sofort in der Liste, ohne dass der Dialog geschlossen oder erneut geöffnet werden muss
