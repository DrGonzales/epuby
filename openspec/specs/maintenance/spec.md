# maintenance Specification

## Purpose

Die Wartung erkennt und beseitigt sicher abgeleitete Dateileichen, repariert
fehlende Cover und macht Abweichungen zwischen Datenbank und Archiv sichtbar,
ohne den Papierkorb ungefragt zu leeren oder EPUBs direkt zu löschen.

## Requirements

### Requirement: Bestandsaufnahme vor jeder Änderung

Die App SHALL über „Wartung …“ eine Vorschau öffnen, die verwaiste Cover,
veraltete Reader-Caches, fehlende Cover, Papierkorb-Dateien sowie Abweichungen
zwischen DB und Archiv (fehlende Archivdateien, unindizierte und nicht
indexierbare EPUBs) mit Anzahl und Größe auflistet. Das Öffnen der Vorschau
SHALL keine Dateien verändern.

#### Scenario: Vorschau zeigt Dateileichen

- **WHEN** der Nutzer „Wartung …“ öffnet und verwaiste Cover, alte Reader-Caches oder Papierkorb-Dateien vorhanden sind
- **THEN** nennt der Dialog jede Kategorie mit Anzahl und Größe, ohne Dateien zu ändern

#### Scenario: Nichts zu tun

- **WHEN** keine Dateileichen, fehlenden Cover oder Abweichungen vorliegen
- **THEN** meldet die Vorschau, dass die Bibliothek in Ordnung ist, und bietet keine ausführbare Bereinigung an

### Requirement: Sichere Standardauswahl

Die Vorschau SHALL das Entfernen verwaister Cover, das Entfernen veralteter
Reader-Caches und das Neuerzeugen fehlender Cover standardmäßig auswählen.
Papierkorb-Leerung und das Verschieben nicht indexierbarer EPUBs in den
Papierkorb SHALL standardmäßig nicht ausgewählt sein und vor der Ausführung
eine zusätzliche Bestätigung verlangen. Ohne Bestätigung SHALL nichts geschehen.

#### Scenario: Standardlauf

- **WHEN** der Nutzer die Vorschau öffnet und ohne weitere Auswahl bestätigt
- **THEN** werden nur verwaiste Cover und veraltete Reader-Caches entfernt sowie fehlende Cover neu erzeugt; Papierkorb und defekte EPUBs bleiben unverändert

#### Scenario: Papierkorb-Leerung abbrechen

- **WHEN** der Nutzer die Papierkorb-Leerung auswählt und die zusätzliche Bestätigung abbricht
- **THEN** bleiben alle Papierkorb-Dateien unverändert

### Requirement: Verwaiste Cover entfernen

Die Wartung SHALL nur Cover-Dateien im Cover-Cache entfernen, auf die kein
Datenbankeintrag verweist. Referenzierte Cover und Dateien außerhalb des
Cover-Caches SHALL dabei unangetastet bleiben.

#### Scenario: Nicht referenziertes Cover

- **WHEN** eine Cover-Datei von keinem Buch referenziert wird und die Bereinigung bestätigt ist
- **THEN** ist diese Datei entfernt und ihre Größe im Bericht als freigegeben verbucht

#### Scenario: Referenziertes Cover bleibt

- **WHEN** mindestens ein Buch auf eine Cover-Datei verweist
- **THEN** bleibt diese Datei auch bei der Cover-Bereinigung erhalten

### Requirement: Veraltete Reader-Caches entfernen

Die Wartung SHALL Reader-Cache-Ordner entfernen, deren Schlüssel zu keiner
aktuell im Archiv liegenden EPUB-Datei passt. Aktuelle Cache-Ordner SHALL
erhalten bleiben.

#### Scenario: Cache einer ersetzten oder gelöschten EPUB

- **WHEN** ein Reader-Cache-Ordner zu keiner Archiv-EPUB mehr gehört und die Bereinigung bestätigt ist
- **THEN** ist der Ordner entfernt und seine Größe im Bericht freigegeben

#### Scenario: Aktueller Cache bleibt

- **WHEN** der Cache-Schlüssel eines Ordners zur Größe und mtime einer Archiv-EPUB passt
- **THEN** bleibt dieser Ordner erhalten

### Requirement: Fehlende Cover neu erzeugen

Für Bücher, deren gespeicherte Cover-Datei fehlt, SHALL die Wartung das Cover
aus der vorhandenen Archiv-EPUB neu extrahieren und unter dem passenden
Cover-Pfad ablegen. Schlägt die Extraktion fehl, nennt der Bericht den Grund
und fährt mit den übrigen Einträgen fort.

#### Scenario: Cover wiederherstellen

- **WHEN** die Cover-Datei eines Buchs fehlt, die Archiv-EPUB vorhanden ist und ein Cover enthält
- **THEN** liegt das Cover nach der Wartung wieder im Cover-Cache und wird in der Bibliothek angezeigt

#### Scenario: EPUB fehlt oder enthält kein Cover

- **WHEN** die Cover-Datei fehlt und die Archiv-EPUB nicht vorhanden ist oder kein Cover enthält
- **THEN** meldet der Bericht diesen Eintrag als Fehler und die übrigen Bücher werden weiter bearbeitet

### Requirement: Papierkorb nur auf ausdrückliche Auswahl leeren

Papierkorb-Dateien unter `.trash/` SHALL nur gelöscht werden, wenn der Nutzer
die Papierkorb-Leerung auswählt und die zusätzliche Bestätigung erteilt. Der
Ordner `.trash/` selbst SHALL bestehen bleiben. Ohne diese Auswahl SHALL der
Papierkorb unverändert bleiben.

#### Scenario: Papierkorb wird geleert

- **WHEN** der Nutzer die Papierkorb-Leerung auswählt und die zusätzliche Bestätigung erteilt
- **THEN** sind die Dateien im Papierkorb dauerhaft entfernt, der Ordner `.trash/` existiert weiter und der Bericht nennt Anzahl und freigegebene Größe

#### Scenario: Papierkorb bleibt ohne Auswahl erhalten

- **WHEN** der Nutzer die Wartung ohne Papierkorb-Auswahl ausführt
- **THEN** sind alle Dateien im Papierkorb unverändert vorhanden

### Requirement: Nicht indexierbare EPUBs nur in den Papierkorb

Die Wartung SHALL nicht indexierbare Archiv-EPUBs ausschließlich in den
Papierkorb `.trash/` verschieben, nie direkt löschen. Gleichnamige Dateien im
Papierkorb SHALL nummeriert abgelegt werden; ein vorhandener DB-Eintrag zur
verschobenen Datei SHALL entfernt werden.

#### Scenario: Defektes EPUB verschieben

- **WHEN** ein nicht indexierbares EPUB im Archiv liegt und der Nutzer das Verschieben in den Papierkorb bestätigt
- **THEN** liegt die Datei nummerierungssicher in `.trash/`, ein zugehöriger DB-Eintrag ist entfernt und das EPUB ist nicht mehr im Archiv

#### Scenario: Namenskollision im Papierkorb

- **WHEN** im Papierkorb bereits eine gleichnamige EPUB liegt
- **THEN** wird die verschobene Datei als „name (2).epub“ abgelegt, ohne die bestehende Datei zu überschreiben

#### Scenario: Defektes EPUB bleibt ohne Auswahl

- **WHEN** der Nutzer das Verschieben defekter EPUBs nicht auswählt
- **THEN** bleibt die Datei im Archiv unverändert und wird nur im Bericht aufgeführt

### Requirement: Abgleich zwischen DB und Archiv

Die Wartung SHALL Abweichungen zwischen Datenbank und Archiv anzeigen und auf
Bestätigung einen Abgleich ausführen, der fehlende Archivdateien aus der DB
entfernt sowie neue oder geänderte Archiv-EPUBs einliest. Nicht indexierbare
Dateien SHALL dabei nur gemeldet und nicht automatisch verschoben werden.

#### Scenario: Fehlende Archivdatei

- **WHEN** ein DB-Eintrag auf eine nicht mehr vorhandene Archivdatei zeigt und der Abgleich bestätigt ist
- **THEN** ist der DB-Eintrag entfernt und die Ansicht zeigt das Buch nicht mehr

#### Scenario: Neues Archiv-EPUB

- **WHEN** ein neues EPUB im Archiv liegt und der Abgleich bestätigt ist
- **THEN** erscheint das Buch nach dem Abgleich mit Metadaten und Cover in der Bibliothek

### Requirement: Ergebnisbericht und Wiederholbarkeit

Nach einer Wartung SHALL die App einen Bericht mit Anzahl und freigegebenen
Bytes je Kategorie sowie Fehlern einzelner Einträge anzeigen. Ein Fehler bei
einem Eintrag SHALL die übrigen Einträge nicht abbrechen; eine unmittelbar
wiederholte Wartung SHALL keine bereits bereinigten Einträge erneut anbieten.

#### Scenario: Teilfehler

- **WHEN** bei der Bereinigung eine Datei nicht entfernt werden kann
- **THEN** werden die übrigen Einträge verarbeitet und der Bericht nennt die fehlgeschlagene Datei mit Grund

#### Scenario: Zweiter Lauf

- **WHEN** die Wartung nach einem erfolgreichen Lauf erneut geöffnet wird
- **THEN** sind die bereinigten Kategorien leer, sofern keine neuen Dateileichen entstanden sind

### Requirement: Sicherer Aktionsrahmen

Die Wartung SHALL ausschließlich innerhalb der konfigurierten Daten-, Cover-,
Reader-Cache- und Papierkorb-Ordner arbeiten, keine Symlinks verfolgen und
während einer laufenden Wartung keine parallele Wartung oder konkurrierende
Datenoperation zulassen. Die Ausführung SHALL die Oberfläche nicht blockieren.

#### Scenario: Symlink im Cover-Cache

- **WHEN** im Cover-Cache ein Symlink liegt
- **THEN** wird das Symlink-Ziel weder gelesen noch gelöscht und der Symlink nicht als verwaistes Cover entfernt

#### Scenario: Paralleler Start

- **WHEN** eine Wartung bereits läuft und der Nutzer die Aktion erneut auslöst
- **THEN** startet keine zweite Wartung und die Oberfläche bleibt bedienbar
