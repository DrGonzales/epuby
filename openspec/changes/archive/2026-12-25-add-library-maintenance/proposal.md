# Proposal: Datenleichen finden und die Bibliothek warten

## Why

Im Betrieb sammeln sich abgeleitete Dateien an, die keinem Buch mehr zugeordnet
sind: verwaiste Cover nach Löschen/Ersetzen, alte Reader-Caches nach
Dateiänderungen, ein gefüllter Papierkorb und im Fehlerfall fehlende Cover oder
nicht indexierbare EPUBs. Todo **25** (`todos.md`) stellt dafür bewusst einen
Spike voran. Der Bestandsscan auf den Realdaten zeigt den Handlungsbedarf:
19 verwaiste Cover (4,8 MB) und 19 EPUBs im Papierkorb (23,8 MB) bei 956
Büchern; DB und Archiv sind ansonsten konsistent, fehlende Cover und veraltete
Reader-Caches traten nicht auf. Künftig sollen solche Reste gar nicht erst
entstehen und der Altbestand sicher über eine Vorschau bereinigbar sein.

## What Changes

- **Wartungsdialog „Wartung …“** in der AppBar mit read-only Vorschau vor jeder
  Änderung: verwaiste Cover, veraltete Reader-Caches, fehlende Cover,
  Papierkorb-Dateien sowie Abweichungen zwischen DB und Archiv (fehlende oder
  nicht indexierbare EPUBs, unindizierte Archivdateien) jeweils mit Anzahl und
  Größe. Die Aktionen sind einzeln wählbar; Papierkorb-Leerung und Verschieben
  defekter EPUBs in `.trash/` sind standardmäßig aus und benötigen eine
  zusätzliche Bestätigung. Nach dem Lauf zeigt ein Bericht Anzahl, freigegebene
  Bytes und Fehler je Eintrag.
- **Sichere Bereinigung**: verwaiste Cover löschen und veraltete Reader-Caches
  entfernen (beides jederzeit aus dem EPUB reproduzierbar), fehlende Cover aus
  dem vorhandenen EPUB neu erzeugen. Papierkorb-Dateien werden nur auf
  ausdrückliche Auswahl dauerhaft gelöscht; defekte/nicht indexierbare EPUBs
  wandern ausschließlich in den Papierkorb, nie direkt ins Nichts.
- **Prävention bei Löschen und Sync**: Beim Löschen eines Buchs sowie beim
  Aktualisieren/Entfernen durch den Sync werden nicht mehr referenzierte Cover
  und der alte Reader-Cache desselben Buchs mit entfernt. Fehlt einem
  unveränderten Buch das Cover, erzeugt der Sync es neu. Der Papierkorb wird
  dabei nie automatisch geleert.
- **Kein automatisches Aufräumen beim Start**: Der Start-Sync repariert nur die
  zu ihm gehörenden Caches; weder Papierkorb noch breite Waisen-Suche laufen
  ungefragt. Die Wartung ist idempotent, arbeitet nur innerhalb der
  konfigurierten Ordner und folgt keinen Symlinks.

**Scope:** Framework-freie Wartungslogik (`epuby/core/maintenance.py`),
gemeinsamer Reader-Cache-Schlüssel, Cache-Pflege in `Library`/Sync, Wartungsdialog
in `epuby/ui/components/`, AppBar-Einstieg, Tests, Hilfe-/README-/KONZEPT-/Todo-25-
Fortschreibung.

**Out-of-Scope:** Automatische Hintergrund-/Startbereinigung, CLI-Schalter für die
Wartung, Wiederherstellungs-UI für den Papierkorb (bleibt manuell im Dateisystem),
Reparatur beschädigter EPUB-Inhalte, Änderungen an Exporten oder am Backup-Format.

## Capabilities

### New Capabilities
- `maintenance`: Bestandsaufnahme der abgeleiteten Dateien und Archiv-Drift,
  Vorschau-/Bestätigungsdialog, sichere Bereinigung/Reparatur, optionales Leeren
  des Papierkorbs und Verschieben defekter EPUBs sowie Schutzregeln.

### Modified Capabilities
- `library-sync`: Sync räumt nicht mehr referenzierte Cover und alte Reader-Caches
  beim Aktualisieren/Entfernen auf und erzeugt fehlende Cover unveränderter Bücher
  neu; der Papierkorb bleibt unangetastet.
- `delete-trash`: Löschen entfernt zusätzlich das nicht mehr benötigte Cover und
  den Reader-Cache des Buchs; der Papierkorb wird weiterhin nie automatisch
  geleert.

## Impact

- `epuby/core/library.py`, `epuby/core/reader.py`, `epuby/core/storage.py`
  (neu): gemeinsame Ablage-Helfer für Cache-Schlüssel und kollisionsfreie
  Namen; Cache-Pflege bei Löschen und Sync, Cover-Neuerzeugung.
- `epuby/core/maintenance.py` (neu): framework-freier Scan, Größenermittlung,
  Aktionen und Ergebnisbericht.
- `epuby/ui/components/maintenance.py` (neu), `epuby/ui/app.py`,
  `epuby/ui/context.py`: Wartungsdialog, AppBar-Einstieg und Betriebs-Flag.
- `tests/test_maintenance.py` (neu) sowie Anpassungen in `tests/test_epuby.py`
  und `tests/test_ui_smoke.py`; `README.md`, `KONZEPT.md`, `todos.md` (Todo 25).
