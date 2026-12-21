# Spec Delta

## MODIFIED Requirements

### Requirement: Filter und Sortierung kombinierbar
Die Bibliothek SHALL Filter nach Autor, Sprache und Sammlung sowie Sortierung
nach Titel (A–Z), Autor (A–Z) und Jahr (neueste) anbieten; Filter und Suche sind
kombinierbar.

#### Scenario: Autor-Filter plus Suche
- **WHEN** ein Autor gewählt und ein Suchbegriff eingegeben ist
- **THEN** enthält die Liste nur Bücher dieses Autors, die zur Suche passen

#### Scenario: Sammlung mit Suche und anderen Filtern kombinieren
- **WHEN** eine Sammlung gewählt, zusätzlich ein Autor und ein Suchbegriff gesetzt sind
- **THEN** enthält die Liste nur Bücher dieser Sammlung, die zum Autor und zur Suche passen

## ADDED Requirements

### Requirement: Sammlungsfilter mit Zählern
Die Bibliothek SHALL in der Toolbar ein Dropdown „Sammlung“ mit „Alle (n)“ und je
Sammlung „Name (n)“ anbieten. Die Zähler SHALL Bücher im aktuellen Such- sowie
Autor-/Sprachfilter zählen (ohne den Sammlungsfilter selbst); „Alle“ nennt alle
passenden Bücher. Nach Änderungen an Bestand oder Zuordnungen SHALL der Filter
aktualisiert werden.

#### Scenario: Zähler je Sammlung
- **WHEN** fünf Bücher vorhanden sind, davon drei in „Urlaub“ und zwei in „Lesekreis“, ohne weitere Filter
- **THEN** zeigt das Dropdown „Alle (5)“, „Urlaub (3)“ und „Lesekreis (2)“

#### Scenario: Zähler mit Suche und anderen Filtern
- **WHEN** ein Sprachfilter und ein Suchbegriff gesetzt sind
- **THEN** zählen die Sammlungsoptionen nur Bücher, die dazu passen, und „Alle“ nennt die Gesamtzahl der passenden Bücher

#### Scenario: Gewählte Sammlung bleibt bei 0 Treffern
- **WHEN** „Urlaub“ gewählt ist und ein Suchbegriff keine Bücher mehr trifft
- **THEN** bleibt „Urlaub (0)“ ausgewählt und die Liste ist leer

#### Scenario: Umbenennen und Löschen der aktiven Sammlung
- **WHEN** die aktive Sammlung umbenannt bzw. gelöscht wird
- **THEN** bleibt bei Umbenennung dieselbe Sammlung ausgewählt und der neue Name erscheint; beim Löschen wechselt der Filter auf „Alle“ und die Ansicht zeigt alle passenden Bücher

#### Scenario: Aktualisierung nach Zuordnung
- **WHEN** ein Buch einer Sammlung hinzugefügt oder daraus entfernt wird
- **THEN** zeigen Dropdown und Liste unmittelbar die aktualisierten Zähler und Bücher
