# Spec Delta

## ADDED Requirements

### Requirement: Sprachfilter gruppiert Sprachvarianten

Der Sprachfilter SHALL gleichbedeutende Schreibweisen eines Sprachcodes zu einer
Option zusammenfassen. Der angezeigte Wert ist der kanonische Sprachcode
(Primärtag in Großbuchstaben, gängige ISO-639-2-Codes auf den 2-Buchstaben-Code
abgebildet); die Auswahl filtert alle Rohvarianten dieser Gruppe ein. Die
gespeicherten Rohwerte und der Import bleiben unverändert.

#### Scenario: Varianten erscheinen als eine Option

- **WHEN** Bücher die Sprachen `de`, `de-DE`, `de_DE`, `deu` und `ger` tragen
- **THEN** zeigt das Sprach-Dropdown genau eine Option „DE (5)“ und keine Einzeloptionen für die Varianten

#### Scenario: Auswahl filtert alle Varianten

- **WHEN** der Nutzer im Sprach-Dropdown „DE“ wählt
- **THEN** enthält die Liste alle Bücher mit `de`, `de-DE`, `de_DE`, `deu` oder `ger`

#### Scenario: Schreibweise und unbekannte Codes

- **WHEN** ein Buch `DE-de` oder `de_DE` trägt bzw. ein unbekannter Code wie `xyz` vorkommt
- **THEN** erscheint die Gruppe als „DE“ bzw. der unbekannte Code als „XYZ“; leere Sprachwerte erzeugen keine Option

## MODIFIED Requirements

### Requirement: Facetten-Zähler an Filtern

Autor- und Sprachfilter SHALL zu jedem Wert die Anzahl der Bücher anzeigen, die
mit dem aktuellen Suchtext und dem jeweils anderen Filter übereinstimmen;
„Alle“ nennt die Gesamtzahl der aktuell passenden Bücher. Beim Sprachfilter
beziehen sich Wert und Anzahl auf die gruppierte Sprache (siehe „Sprachfilter
gruppiert Sprachvarianten“).

#### Scenario: Anzahl je Autor

- **WHEN** drei Bücher von „Müller, Anna“ und zwei von „Kang, Han“ in der Bibliothek sind
- **THEN** zeigt das Autor-Dropdown „Müller, Anna (3)“ und „Kang, Han (2)“

#### Scenario: Suche plus Sprachfilter

- **WHEN** ein Suchbegriff und der Sprachfilter „DE“ aktiv sind
- **THEN** zählen die Autoren-Optionen nur Bücher, die zur Suche passen und deren Sprache zur Gruppe „DE“ gehört

#### Scenario: Zähler nach Änderungen

- **WHEN** ein Buch importiert, bearbeitet oder gelöscht wurde
- **THEN** zeigen die Filter nach dem Refresh die aktualisierten Anzahlen
