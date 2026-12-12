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
