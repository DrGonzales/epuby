# search-filter Specification

## Purpose

Nutzer finden Bücher in großen Sammlungen schnell über Volltextsuche, Filter und
Sortierung – kombiniert und ohne merkliche Verzögerung.

## Requirements

### Requirement: Volltextsuche (FTS5)
Die Suche SHALL Titel, Autoren, Serie, Verlag, Beschreibung und Tags über einen
FTS5-Index durchsuchen, inklusive Präfix-Suche; die Eingabe wird nach 250 ms
Debounce ausgewertet.

#### Scenario: Präfix-Treffer
- **WHEN** der Nutzer „drach“ eingibt und ein Buch „Der Drachenreiter“ existiert
- **THEN** erscheint das Buch in der Ergebnisliste

#### Scenario: Mehrere Begriffe
- **WHEN** der Nutzer mehrere Wörter eingibt
- **THEN** werden Bücher gefunden, die alle Begriffe (als Präfixe) enthalten

### Requirement: Filter und Sortierung kombinierbar
Die Bibliothek SHALL Filter nach Autor und Sprache sowie Sortierung nach Titel (A–Z),
Autor (A–Z) und Jahr (neueste) anbieten; Filter und Suche sind kombinierbar.

#### Scenario: Autor-Filter plus Suche
- **WHEN** ein Autor gewählt und ein Suchbegriff eingegeben ist
- **THEN** enthält die Liste nur Bücher dieses Autors, die zur Suche passen

### Requirement: Fallback bei exotischer FTS-Eingabe
Bei FTS-Syntaxfehlern SHALL die Suche auf eine einfache LIKE-Suche über Titel,
Autoren, Verlag und Serie ausweichen, statt abzustürzen.

#### Scenario: Sonderzeichen-Eingabe
- **WHEN** die Eingabe eine ungültige FTS5-Query ergibt
- **THEN** liefert die LIKE-Suche Ergebnisse und die App bleibt bedienbar

### Requirement: Facetten-Zähler an Filtern

Autor- und Sprachfilter SHALL zu jedem Wert die Anzahl der Bücher anzeigen, die
mit dem aktuellen Suchtext und dem jeweils anderen Filter übereinstimmen;
„Alle“ nennt die Gesamtzahl der aktuell passenden Bücher.

#### Scenario: Anzahl je Autor
- **WHEN** drei Bücher von „Müller, Anna“ und zwei von „Kang, Han“ in der Bibliothek sind
- **THEN** zeigt das Autor-Dropdown „Müller, Anna (3)“ und „Kang, Han (2)“

#### Scenario: Suche plus Sprachfilter
- **WHEN** ein Suchbegriff und der Sprachfilter „de“ aktiv sind
- **THEN** zählen die Autoren-Optionen nur Bücher, die zur Suche passen und auf Deutsch sind

#### Scenario: Zähler nach Änderungen
- **WHEN** ein Buch importiert, bearbeitet oder gelöscht wurde
- **THEN** zeigen die Filter nach dem Refresh die aktualisierten Anzahlen

### Requirement: Gewählter Filterwert bleibt verfügbar

Ein gewählter Filterwert SHALL auch dann in der Liste bleiben, wenn seine
Trefferzahl auf 0 sinkt, damit der Filter nicht still zurückspringt.

#### Scenario: Keine Treffer für den gewählten Autor
- **WHEN** ein Autor gewählt ist und der Suchtext kein Buch dieses Autors mehr trifft
- **THEN** bleibt die Option „Autor (0)“ ausgewählt und die Liste zeigt 0 Treffer
