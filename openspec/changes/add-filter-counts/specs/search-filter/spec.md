# Spec Delta

## ADDED Requirements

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
