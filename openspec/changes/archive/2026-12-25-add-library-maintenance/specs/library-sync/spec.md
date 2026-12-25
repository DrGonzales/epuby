# Spec Delta

## ADDED Requirements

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
