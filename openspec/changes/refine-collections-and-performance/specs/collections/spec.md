# Spec Delta

## ADDED Requirements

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
