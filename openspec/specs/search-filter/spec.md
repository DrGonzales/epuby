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
