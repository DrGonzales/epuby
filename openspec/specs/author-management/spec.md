# author-management Specification

## Purpose

Nutzer können abweichende Schreibweisen von Autor:innen-Namen im Bestand erkennen,
kontrolliert zusammenführen oder in die jeweils andere Namensform umwandeln, ohne die
EPUB-Dateien zu verändern.

## Requirements

### Requirement: Dialogzugang und Namensauswahl
Die Bibliothek SHALL über eine Schaltfläche in der Toolbar einen Dialog
„Autor:innen-Namen vereinheitlichen“ öffnen. Der Dialog SHALL alle vorhandenen
Autor:innen zur Auswahl anbieten und ohne Vorauswahl starten. Gibt es keine
Autor:innen im Bestand, SHALL die App nur einen Hinweis anzeigen und keinen leeren
Dialog öffnen.

#### Scenario: Dialog öffnen
- **WHEN** der Nutzer die Toolbar-Schaltfläche klickt und Bücher mit Autor:innen vorhanden sind
- **THEN** öffnet sich der Dialog mit einem Dropdown aller vorhandenen Autor:innen und leerer Auswahl

#### Scenario: Keine Autor:innen vorhanden
- **WHEN** der Nutzer die Toolbar-Schaltfläche in einer Bibliothek ohne Autor:innen klickt
- **THEN** erscheint ein Hinweis und es öffnet sich kein Dialog

### Requirement: Varianten- und Umwandlungsvorschläge
Für den gewählten Namen SHALL der Ziel-Dropdown Schreibweisen anbieten, die im Bestand
als Varianten desselben Namens erkannt werden (Unterschiede bei Groß-/Kleinschreibung,
Satzzeichen/Leerzeichen sowie „Vorname Nachname“ gegenüber „Nachname, Vorname“). Zusätzlich
SHALL die Umwandlung zwischen diesen beiden Formen angeboten werden, sofern sie eindeutig
möglich ist. Der bisherige Name selbst und Dubletten SHALL nicht vorkommen; Vorschläge
sind alphabetisch sortiert.

#### Scenario: Komma- und Normalschreibweise
- **WHEN** die Bibliothek „Fanu, Sheridan le“ und „Sheridan le Fanu“ enthält und der Nutzer einen der beiden Namen wählt
- **THEN** enthält der Ziel-Dropdown genau einmal die jeweils andere Schreibweise

#### Scenario: Groß-/Kleinschreibung und Satzzeichen
- **WHEN** „Han Kang“ und „HAN KANG“ bzw. „J.R.R. Tolkien“ und „J. R. R. Tolkien“ im Bestand vorkommen
- **THEN** werden die jeweils abweichenden Schreibweisen als Variante vorgeschlagen

#### Scenario: Umwandlung ohne vorhandene Variante
- **WHEN** nur „Han Kang“ im Bestand vorkommt und der Nutzer diesen Namen wählt
- **THEN** bietet der Ziel-Dropdown „Kang, Han“ zur Umwandlung an

#### Scenario: Keine eindeutige Zielform
- **WHEN** der gewählte Name weder eine vorhandene Variante noch eine eindeutig umwandelbare Form hat (z. B. ein einzelnes Wort)
- **THEN** bleibt der Ziel-Dropdown ohne Optionen und der Dialog weist darauf hin

### Requirement: Vorschau und ausdrückliche Bestätigung
Nach der Wahl des bisherigen Namens SHALL der Dialog alle betroffenen Buchtitel in einer
Vorschau auflisten. Die Umbenennen-Aktion SHALL erst verfügbar sein, wenn ein vom
bisherigen Name verschiedener Zielname gewählt ist. Vor dem Speichern SHALL eine
Bestätigung mit Anzahl und Namen (alt → neu) erscheinen; Abbrechen in Dialog oder
Bestätigung lässt alle Daten unverändert.

#### Scenario: Vorschau der betroffenen Bücher
- **WHEN** der Nutzer einen vorhandenen Namen wählt
- **THEN** listet die Vorschau genau die Bücher auf, deren Autor:innen diesen exakten Namen enthalten

#### Scenario: Aktion vor Auswahl deaktiviert
- **WHEN** noch kein bisheriger Name oder noch kein gültiger Zielname gewählt ist
- **THEN** ist die Umbenennen-Schaltfläche deaktiviert

#### Scenario: Bestätigung und Abbruch
- **WHEN** der Nutzer „Umbenennen“ klickt und in der Rückfrage „Abbrechen“ wählt
- **THEN** bleibt die Datenbank unverändert und der Umbenennen-Dialog bleibt geöffnet

### Requirement: Konsistente und atomare Umbenennung
Die bestätigte Umbenennung SHALL in allen Büchern, die den bisherigen Namen als exakten
Eintrag in ihren Autor:innen tragen, diesen durch den Zielnamen ersetzen. Kommt der
Zielname im selben Buch bereits vor, SHALL er nur einmal vorkommen; die Reihenfolge der
übrigen Namen bleibt erhalten. Der Sortiername SHALL bei geändertem ersten Namen auf den
neuen ersten Namen gesetzt werden. Die Änderung ist eine reine DB-Änderung und atomar.

#### Scenario: Einzelnes Buch umbenennen
- **WHEN** der Nutzer die Umbenennung für ein Buch mit dem bisherigen Namen bestätigt
- **THEN** enthält die Datenbank nur noch den Zielnamen und die EPUB-Datei ist unverändert

#### Scenario: Varianten zusammenführen und Dubletten vermeiden
- **WHEN** ein Buch die Autor:innen „Müller, Anna; Han Kang“ trägt und „Han Kang“ in „Müller, Anna“ umbenannt wird
- **THEN** enthält das Buch nur einmal „Müller, Anna“ und keine übrig gebliebene Dublette

#### Scenario: Sortiername folgt dem ersten Namen
- **WHEN** der erste Autor eines Buchs umbenannt wird bzw. ein Buch ohne Autor:innen den ersten Namen erhält
- **THEN** entspricht der Sortiername dem neuen ersten Namen; bei unverändertem ersten Namen bleibt er erhalten

#### Scenario: Fehlschlag ändert nichts
- **WHEN** die Umbenennung während des Speicherns fehlschlägt
- **THEN** bleiben alle betroffenen Bücher unverändert und die App meldet einen Fehler

### Requirement: Aktualisierung nach der Umbenennung
Nach erfolgreicher Umbenennung SHALL die Bibliothek aktualisiert werden: Die
Volltextsuche findet den neuen Namen, Autorfilter und Zähler zeigen nur noch den neuen
Namen, und war der bisherige Name als Autorfilter aktiv, ist danach der Zielname gewählt.
Die App SHALL die Anzahl der umbenannten Bücher melden.

#### Scenario: Filter folgt der Umbenennung
- **WHEN** der Autorfilter auf „Han Kang“ gesetzt ist und dieser Name in „Kang, Han“ umbenannt wird
- **THEN** ist der Filter danach auf „Kang, Han“ gesetzt und die Bücher bleiben sichtbar

#### Scenario: Suche nach neuem Namen
- **WHEN** „Han Kang“ in „Kang, Han“ umbenannt wurde und der Nutzer nach „Kang“ sucht
- **THEN** findet die Volltextsuche die umbenannten Bücher unter dem neuen Namen
