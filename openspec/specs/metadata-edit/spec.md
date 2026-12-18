# metadata-edit Specification

## Purpose

Nutzer können Metadaten ihrer Bücher direkt in der App pflegen; Änderungen sind
dauerhaft, ohne die EPUB-Dateien zu verändern.

## Requirements

### Requirement: Editierbare Felder im Detail-Dialog
Der Detail-Dialog SHALL Titel, Autor(en) (mit Semikolon getrennt), Serie und Tags
(kommagetrennt) editierbar machen; Datei-Infos (Verlag, Datum, Sprache, Identifier,
Dateiname, Größe, Beschreibung) sind schreibgeschützt angezeigt.

#### Scenario: Speichern einer Änderung
- **WHEN** der Nutzer Titel/Tags ändert und „Speichern“ klickt
- **THEN** wird der Dialog geschlossen, die Änderung ist in der DB gespeichert und die Ansicht aktualisiert

### Requirement: Persistenz nur in der DB
Metadaten-Änderungen SHALL ausschließlich in der DB gespeichert werden; die
EPUB-Datei im Archiv bleibt byte-identisch (Entscheidung 11.12.2026).

#### Scenario: Datei bleibt unangetastet
- **WHEN** Metadaten gespeichert werden
- **THEN** ist der SHA-256 der EPUB-Datei unverändert

### Requirement: Änderungen wirken auf Suche und Filter
Gespeicherte Änderungen SHALL sofort im FTS-Index und in den Filter-Dropdowns
(Autoren, Sprachen) wirksam sein.

#### Scenario: Neuer Tag wird findbar
- **WHEN** ein Tag „fantasy“ gespeichert wird
- **THEN** findet die Volltextsuche nach „fantasy“ das Buch

### Requirement: Gruppen-Metadaten-Änderung
Die App SHALL für eine Auswahl von Büchern einen Dialog „Metadaten bearbeiten“ für
Serie, Tags und Autor:innen anbieten; nur ausgefüllte Felder werden angewendet (leere
Felder lassen bestehende Werte unverändert). Autor:innen werden standardmäßig ohne
Dubletten hinzugefügt; Ersetzen bestehender Autor:innen erfordert eine ausdrückliche
Option mit Warnung und Bestätigung. Der Sortiername wird konsistent mitgeführt;
Änderungen wirken nur in der DB und sofort in Suche/Filtern.

#### Scenario: Tags für drei Bücher setzen
- **WHEN** drei Bücher ausgewählt sind und der Nutzer im Gruppen-Dialog Tags „urlaub, favorit“ speichert
- **THEN** haben alle drei Bücher diese Tags (ersetzt bisherige Tags) und sind über „urlaub“ findbar

#### Scenario: Leeres Feld ändert nichts
- **WHEN** im Gruppen-Dialog nur Serie ausgefüllt ist und Tags sowie Autor:innen leer bleiben
- **THEN** bleibt die Serie aller ausgewählten Bücher gesetzt und deren Tags und Autor:innen unverändert

#### Scenario: Autor:innen standardmäßig hinzufügen
- **WHEN** drei Bücher ausgewählt sind, ein Buch bereits „Han Kang“ trägt, und der Nutzer im Gruppen-Dialog Autor:innen „Han Kang; Anna Müller“ ohne Ersetzen-Option übernimmt
- **THEN** tragen alle drei Bücher „Han Kang“ und „Anna Müller“ ohne doppelte Namen, und die übrigen Autor:innen bleiben erhalten

#### Scenario: Vorhandene Namen nicht doppeln
- **WHEN** ein ausgewähltes Buch bereits „Han Kang“ trägt und „Han Kang“ erneut hinzugefügt wird
- **THEN** bleibt der Name nur einmal in der Autorenliste und das Buch zählt nicht als geändert

#### Scenario: Ersetzen nur ausdrücklich mit Warnung und Bestätigung
- **WHEN** der Nutzer im Gruppen-Dialog die Option „Bestehende Autor:innen ersetzen“ aktiviert und „Anna Müller“ übernimmt
- **THEN** erscheint eine Warnung und vor dem Anwenden eine Rückfrage; erst nach Bestätigung werden die bisherigen Autor:innen aller ausgewählten Bücher durch „Anna Müller“ ersetzt

#### Scenario: Abbruch der Ersetzen-Rückfrage
- **WHEN** der Nutzer die Rückfrage zum Ersetzen der Autor:innen abbricht
- **THEN** bleiben die Autor:innen aller ausgewählten Bücher unverändert

#### Scenario: Sortiername und Suche nach Gruppen-Edit
- **WHEN** Bücher ohne Autor:innen „Anna Müller“ erhalten oder durch Ersetzen dieser Name der erste Autor wird
- **THEN** ist der Sortiername „Anna Müller“, die Volltextsuche findet den Namen und die Autorfilter-Zähler sind aktualisiert

#### Scenario: Leere Autor:innen-Eingabe mit Ersetzen-Option
- **WHEN** die Ersetzen-Option aktiviert ist, das Autor:innen-Feld aber leer bleibt
- **THEN** werden weder Autor:innen ersetzt noch eine Rückfrage angezeigt
