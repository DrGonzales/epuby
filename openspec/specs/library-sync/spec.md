# library-sync Specification

## Purpose

Die Bibliothek hält Metadaten und Cover der EPUB-Sammlung in SQLite konsistent zum
Archiv-Ordner (Quelle der Wahrheit für Dateien), ohne manuelle Pflege zu verlieren.

## Requirements

### Requirement: Archiv-Sync beim App-Start
Die App SHALL beim Start den Archiv-Ordner scannen und die DB abgleichen: neue EPUBs
werden importiert (Metadaten + Cover), geänderte aktualisiert, entfernte Dateien aus
der DB gelöscht.

#### Scenario: Neues EPUB im Archiv
- **WHEN** eine neue `.epub`-Datei im Archiv liegt und die App startet
- **THEN** erscheint das Buch mit Metadaten und (falls vorhanden) Cover in der Bibliothek

#### Scenario: Datei aus Archiv entfernt
- **WHEN** eine Archiv-Datei gelöscht wurde und die App startet
- **THEN** wird der zugehörige DB-Eintrag entfernt (inkl. FTS-Index)

### Requirement: Schnelle Änderungsprüfung
Der Sync SHALL Änderungen über Größe + mtime erkennen und SHA-256 nur bei Verdacht
berechnen; inhaltlich unveränderte Dateien gelten als unverändert.

#### Scenario: Datei nur berührt, Inhalt gleich
- **WHEN** sich mtime/Größe ändern, der SHA-256-Hash aber identisch bleibt
- **THEN** zählt das Buch als „unchanged“ und manuelle Felder bleiben unangetastet

### Requirement: Manuelle Felder bleiben erhalten
Der Sync SHALL manuelle Felder (Serie, Tags, Rating, Sortiertitel) bei Datei-Updates
erhalten; nur dateiabgeleitete Felder werden überschrieben.

#### Scenario: Neuauflage einer Datei
- **WHEN** eine Archiv-Datei ersetzt wird und das Buch manuelle Tags/Serie hat
- **THEN** sind Tags und Serie nach dem Sync unverändert vorhanden

### Requirement: Cover-Cache
Der Sync SHALL Cover aus dem EPUB extrahieren (EPUB3 `cover-image`, EPUB2 `meta cover`,
Fallback Bild-Item mit „cover“) und als Datei unter `covers/<hash-prefix>.<ext>` im
Datenordner cachen.

#### Scenario: Buch mit Cover
- **WHEN** ein EPUB ein Coverbild enthält
- **THEN** liegt eine Cache-Datei im Datenordner und die Karte zeigt das Cover

#### Scenario: Buch ohne Cover
- **WHEN** ein EPUB kein Coverbild enthält
- **THEN** zeigt die UI ein Platzhalter-Icon statt eines Covers

### Requirement: Cache-Pflege beim Sync

Der Sync SHALL beim Aktualisieren oder Entfernen eines Buchs dessen altes Cover
entfernen, wenn kein Datenbankeintrag mehr darauf verweist, und den Reader-Cache
zur bisherigen Datei entfernen, wenn keine Archiv-EPUB mehr dazu passt. Fehlt
bei einem unveränderten Buch die referenzierte Cover-Datei, SHALL der Sync das
Cover aus der EPUB neu erzeugen. Papierkorb-Dateien SHALL unangetastet bleiben.

#### Scenario: EPUB mit neuem Inhalt ersetzt

- **WHEN** eine Archiv-EPUB ersetzt wird und der Sync ein neues Cover erzeugt
- **THEN** ist das nicht mehr referenzierte alte Cover entfernt und der alte Reader-Cache passt nicht mehr zur Datei und ist entfernt

#### Scenario: EPUB aus dem Archiv entfernt

- **WHEN** eine Archiv-EPUB fehlt und der Sync den DB-Eintrag entfernt
- **THEN** werden auch das nicht mehr referenzierte Cover und der zugehörige Reader-Cache entfernt

#### Scenario: Cover-Datei eines unveränderten Buchs fehlt

- **WHEN** Größe und mtime einer EPUB unverändert sind, aber die in der DB referenzierte Cover-Datei fehlt
- **THEN** extrahiert der Sync das Cover erneut und die Karte zeigt es wieder an

#### Scenario: Papierkorb bleibt unberührt

- **WHEN** der Sync läuft und Dateien im Papierkorb liegen
- **THEN** bleiben diese Dateien unverändert vorhanden
