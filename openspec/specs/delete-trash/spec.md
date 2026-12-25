# delete-trash Specification

## Purpose

Löschen ist sicher und umkehrbar: Bücher verschwinden aus der Bibliothek, die
Dateien bleiben im Papierkorb wiederherstellbar.

## Requirements

### Requirement: Löschen nur mit Rückfrage
Die App SHALL vor dem Löschen einen Bestätigungsdialog zeigen, der erklärt, dass
die EPUB in den Papierkorb (`.trash/` im Archiv) wandert und wiederherstellbar ist.

#### Scenario: Abbrechen
- **WHEN** der Nutzer im Bestätigungsdialog „Abbrechen“ wählt
- **THEN** bleiben Buch und Datei unverändert erhalten

#### Scenario: Bestätigen
- **WHEN** der Nutzer „Löschen“ bestätigt
- **THEN** ist der DB-Eintrag entfernt, die Datei liegt im `.trash/`-Ordner und die Ansicht aktualisiert sich

### Requirement: Papierkorb wird vom Sync ignoriert
Der Archiv-Sync SHALL `.trash/` nicht als Bibliotheksbestand behandeln; gelöschte
Bücher kommen beim nächsten Start nicht zurück.

#### Scenario: Sync nach Löschen
- **WHEN** nach einem Löschvorgang der Sync läuft
- **THEN** wird das gelöschte Buch nicht erneut importiert

### Requirement: Kollisionsfreie Papierkorb-Namen
Bei Namensgleichheit im Papierkorb SHALL die Datei nummeriert abgelegt werden
(„name (2).epub“), ohne bestehende Papierkorb-Dateien zu überschreiben.

#### Scenario: Gleichnamiges Buch zweimal gelöscht
- **WHEN** zwei Bücher gleichen Dateinamens nacheinander gelöscht werden
- **THEN** liegen beide Dateien (nummeriert) im Papierkorb

### Requirement: Mehrfach-Löschen
Die App SHALL eine Auswahl von Büchern mit einer gemeinsamen Rückfrage löschen
(Anzahl wird genannt); alle DB-Einträge werden entfernt und alle EPUB-Dateien
nummerierungssicher in den Papierkorb (`.trash/`) verschoben.

#### Scenario: Drei Bücher auf einmal löschen
- **WHEN** drei Bücher ausgewählt sind und der Nutzer die gemeinsame Rückfrage bestätigt
- **THEN** sind alle drei aus der Bibliothek entfernt, ihre Dateien liegen im Papierkorb und die Ansicht aktualisiert sich

#### Scenario: Abbrechen der Mehrfach-Rückfrage
- **WHEN** der Nutzer „Abbrechen“ wählt
- **THEN** bleiben alle ausgewählten Bücher samt Dateien unverändert

### Requirement: Abgeleitete Dateien beim Löschen bereinigen

Beim bestätigten Löschen eines Buchs SHALL die App dessen Reader-Cache
entfernen und das zugehörige Cover aus dem Cover-Cache entfernen, sofern kein
anderer Datenbankeintrag mehr darauf verweist. Ein Fehler beim Entfernen dieser
abgeleiteten Dateien SHALL das Löschen von DB-Eintrag und EPUB nicht verhindern.

#### Scenario: Cover und Reader-Cache entfernen

- **WHEN** ein Buch gelöscht wird, dessen Cover kein anderes Buch referenziert und dessen Reader-Cache zur EPUB gehört
- **THEN** sind DB-Eintrag, Reader-Cache und Cover entfernt und die EPUB liegt im Papierkorb

#### Scenario: Gemeinsam referenziertes Cover bleibt

- **WHEN** ein Buch gelöscht wird und ein anderes Buch auf dieselbe Cover-Datei verweist
- **THEN** bleibt dieses Cover erhalten

#### Scenario: Fehler bei abgeleiteter Datei

- **WHEN** der Reader-Cache oder das Cover nicht entfernt werden kann
- **THEN** ist das Buch trotzdem aus der DB entfernt und seine EPUB liegt im Papierkorb

### Requirement: Papierkorb wird nicht automatisch geleert

Weder Löschen noch Sync noch App-Start SHALL vorhandene Dateien im Papierkorb
`.trash/` entfernen. Ein Leeren SHALL ausschließlich über die ausdrücklich
bestätigte Wartungsaktion möglich sein.

#### Scenario: Späteres Löschen lässt alten Papierkorb unberührt

- **WHEN** im Papierkorb bereits Dateien liegen und ein weiteres Buch gelöscht oder die App neu gestartet wird
- **THEN** bleiben die vorhandenen Papierkorb-Dateien erhalten und die neu gelöschte EPUB kommt hinzu
