# Design: Wartung & Dateileichen

## Context

Siehe `proposal.md` (Motivation, Todo 25) und die Spezifikationen unter
`specs/`. Ausgangslage im Code:

- `Library.sync()` (`epuby/core/library.py`) scannt nur `.epub`-Dateien direkt im
  Archiv, ignoriert `.trash/` und verwaltet Cover über
  `covers/<sha256-prefix>.<ext>`. Beim Entfernen/Aktualisieren bleiben alte Cover
  und Reader-Caches liegen; fehlende Cover unveränderter Bücher werden nicht
  geprüft.
- `EpubReader` (`epuby/core/reader.py`) berechnet den Cache-Schlüssel
  `re.sub(r"\W+", "_", stem)[:60] + f"_{size}_{int(mtime)}"` lokal und
  extrahiert nach `<datenordner>/reader/<key>/`.
- `Library.delete()` verschiebt die EPUB kollisionssicher nach `.trash/` und
  entfernt den DB-Eintrag, lässt Cover und Reader-Cache aber zurück.
- `Repository` hält eine SQLite-Verbindung mit `check_same_thread=True`;
  Worker-Threads dürfen sie nicht mitbenutzen (bestehendes Muster: DB-freie
  Arbeit im Worker, DB-Zugriff im UI-Thread bzw. eigene Verbindung).
- Der Bestandsscan (Spike) über 956 EPUBs brauchte für die reine
  `read_metadata`-Prüfung aller Dateien ca. 1,8 s; ein Scan ist damit auch mit
  Vollprüfung sinnvoll, muss aber außerhalb des UI-Threads laufen.

## Goals / Non-Goals

**Goals:**
- Einmalige, sichere Bestandsaufnahme und Bereinigung über einen Dialog mit
  Vorschau, Standardauswahl, Zusatzbestätigung und Ergebnisbericht.
- Prävention: Löschen/Sync räumen die zugehörigen abgeleiteten Dateien auf;
  fehlende Cover unveränderter Bücher werden wiederhergestellt.
- Fachlogik framework-frei, testbar ohne GUI; UI nur als dünne Flet-Schicht.
- Keine automatische Papierkorb-Leerung und keine automatische Waisenjagd beim
  Start.

**Non-Goals:**
- CLI-Schalter für die Wartung (der framework-freie Kern bleibt dafür nutzbar).
- Wiederherstellungs-UI für `.trash/` oder Reparatur beschädigter EPUB-Inhalte.
- Änderungen an Backup-Format, Export oder Metadaten-Semantik.

## Decisions

1. **Gemeinsame Ablage-Helfer in `epuby/core/storage.py` (neu).**
   `reader_cache_key(epub_path, size=None, mtime=None)`, `cover_rel_path(hash,
   ext)` und `unique_path(target)` (bisher `_unique_path` in `library.py`)
   werden zentralisiert. `EpubReader`, `Library` und die Wartung nutzen
   dieselbe Schlüssel-/Namensbildung, damit Cache-Berechnung und Bereinigung
   nicht auseinanderlaufen. `Library._unique_path` bleibt als dünner Alias
   erhalten, falls bestehende Aufrufer/Tests ihn nutzen.
   *Alternative:* Schlüssel in `reader.py` lassen und in der Wartung duplizieren
   – driftanfällig und bringt schwere Reader-Abhängigkeiten in Core-Code.

2. **Wartungskern `epuby/core/maintenance.py` (neu), rein framework-frei.**
   - `scan_maintenance(archive_dir, data_dir, books)` ist eine reine
     Bestandsaufnahme ohne Schreibzugriff: `books` ist eine DB-Momentaufnahme
     (`all_books()`), die die UI im UI-Thread zieht; Dateisystemarbeit läuft im
     Worker. So wird die SQLite-Verbindung nicht threadsübergreifend benutzt und
     die Vorschau ändert garantiert keine Dateien/DB.
   - Kategorien: verwaiste Cover (Dateien unter `covers/`, auf die kein
     `cover_path` zeigt), veraltete Reader-Cache-Ordner (Name passt zu keinem
     aktuellen `reader_cache_key` einer Archiv-EPUB), fehlende Cover (DB zeigt
     auf nicht vorhandene Datei), Papierkorb-Dateien unter `.trash/` (Anzahl,
     Bytes, davon EPUBs), DB-/Archiv-Drift (DB-Einträge ohne Archivdatei,
     unindizierte Archiv-EPUBs) und nicht indexierbare EPUBs (`read_metadata`
     schlägt fehl). Alle Listen deterministisch sortiert, mit Größen.
   - Aktionen als getrennte Funktionen plus Orchestrierung
     `run_maintenance(archive_dir, data_dir, options)` mit
     `MaintenanceOptions` (Default: Cover/Cache bereinigen, fehlende Cover
     reparieren, Abgleich; `empty_trash=False`, `trash_invalid=False`).
     `run_maintenance` öffnet im aufrufenden Worker-Thread eine frische
     `Library`-Verbindung, arbeitet darauf und schließt sie; die UI-Verbindung
     bleibt unberührt und lädt danach neu. Jede Aktion prüft die aktuelle Lage
     erneut (keine blinde Ausführung veralteter Vorschaupfade) und fängt Fehler
     je Eintrag ab.
   - Reihenfolge im Lauf: optional defekte EPUBs in den Papierkorb verschieben
     (kollisionssicher; bei vorhandenem DB-Eintrag über die Lösch-Semantik samt
     Cache-Bereinigung), optional Sync, fehlende Cover reparieren, verwaiste
     Cover entfernen, veraltete Reader-Caches entfernen, zuletzt optional
     Papierkorb leeren. So werden neu entstandene Waisen im selben Lauf
     mitgenommen.
   - Ergebnis `MaintenanceResult` mit Zählern/Bytes je Kategorie, Sync-Statistik,
     `library_changed` und Fehlerliste; `freed_bytes` zählt nur tatsächlich
     gelöschte Bytes (verschobene EPUBs nicht doppelt).

3. **Sicherheitsregeln zentral in der Wartung.**
   Dateisystem-Traversierung nutzt `os.scandir`/`os.walk(followlinks=False)`,
   prüft `is_symlink()` und `is_file(follow_symlinks=False)` bzw.
   `is_dir(follow_symlinks=False)`; Symlinks werden weder gelesen noch gelöscht.
   Vor Lösch-/Schreiboperationen wird geprüft, dass das Ziel als echtes Kind
   innerhalb der jeweiligen Wurzel (`covers/`, `reader/`, `.trash/`, Archiv)
   liegt und kein Symlink ist. `.trash/` selbst bleibt beim Leeren bestehen;
   Symlinks darin werden übersprungen. Fehler einzelner Einträge werden
   gesammelt und brechen den Lauf nicht ab. Alle Schritte sind idempotent.

4. **Prävention in `Library`.**
   - `delete()` liest vor dem Entfernen die DB-Zeile (für `file_mtime`,
     `cover_path`), verschiebt wie bisher die EPUB, löscht den DB-Eintrag und
     entfernt danach Reader-Cache (Schlüssel aus altem `file_path` + Größe +
     mtime) sowie das Cover, falls kein anderer DB-Eintrag mehr darauf verweist.
     Fehler dabei werden geloggt und verhindern das Löschen nicht.
   - `sync()` ergänzt drei Pfade: (a) unverändertes Buch mit nicht mehr
     vorhandener Cover-Datei → Cover erneut extrahieren/schreiben und ggf.
     `cover_path` aktualisieren; (b) ersetztes Buch → nach erfolgreichem Upsert
     altes Cover (nur falls unreferenziert) und alten Reader-Cache entfernen;
     (c) entferntes Buch → nach DB-Löschung Cover und Reader-Cache entfernen.
     Papierkorb und fremde/frische Caches bleiben unangetastet.
   - `_cache_cover` nutzt weiterhin `extract_cover` und den gemeinsamen
     Cover-Pfad; das Verhalten für neue Bücher bleibt gleich.

5. **Fehlende Cover reparieren.**
   Für DB-Einträge mit nicht vorhandener `cover_path`-Datei wird das Cover aus
   der Archiv-EPUB extrahiert und unter dem sicheren erwarteten Pfad
   (`cover_rel_path` bzw. vorhandener gültiger Relativpfad) geschrieben; bei
   abweichendem Ergebnis wird `cover_path` in der Worker-DB aktualisiert. Fehlt die
   EPUB, liefert `extract_cover` nichts oder tritt ein Schreibfehler auf, wird
   das als Fehler gemeldet und weitergemacht. Bücher ohne `cover_path` werden
   nicht als „fehlend“ gewertet (kein Cover ist ein gültiger Zustand).

6. **Defekte EPUBs und Abgleich.**
   Die Vollprüfung nutzt `read_metadata` für jede Top-Level-`.epub` (analog
   Sync-Auswahl: keine Unterordner, keine Symlinks, kein `.trash`). Defekte
   EPUBs werden nur gelistet; die Option „in Papierkorb verschieben“ nutzt
   `unique_path` und dieselbe Ablage wie `Library.delete()`, nie `unlink` auf
   die Archivdatei. Der Abgleich ruft `Library.sync()` auf; defekte Dateien
   bleiben dabei als Fehler gemeldet und werden nicht automatisch verschoben.

7. **UI `epuby/ui/components/maintenance.py` (neu) und AppBar-Einstieg.**
   - AppBar erhält eine `ft.IconButton` (z. B. `CLEANING_SERVICES`) mit Tooltip
     „Wartung …“; der Dialog ist modal und folgt dem bestehenden
     `AlertDialog`/`page.show_dialog`-Muster.
   - Beim Öffnen wird zunächst „Bestand wird geprüft …“ gezeigt; der Scan läuft
     mit `asyncio.to_thread` (DB-Snapshot vorher im UI-Thread), danach wird die
     Vorschau mit `ft.Checkbox`-Zeilen, Anzahl/Größe, Detailhinweisen (Drift/
     Defekte) und deaktivierter Aktion ohne auswählbare Einträge aufgebaut.
     Standard: Cover/Cache/fehlende Cover/Abgleich an (sofern vorhanden),
     Papierkorb und defekte EPUBs aus.
   - Sind Papierkorb-Leerung oder defekte EPUBs ausgewählt, erscheint vor dem
     Lauf ein zusätzlicher Bestätigungsdialog mit konkreter Folge; Abbruch
     kehrt zur Vorschau zurück. Während des Laufs sind Aktionen deaktiviert,
     `dialog.data["esc"] = False` verhindert versehentliches Schließen, und ein
     lokales Running-Flag blockiert Doppelstarts. Zusätzlich prüft die App ein
     leichtes Betriebs-Flag in `AppContext` (Import, Backup/Restore, Wartung),
     damit keine konkurrierenden Datenoperationen starten; Fehler räumen es in
     `finally` auf.
   - Nach Abschluss zeigt derselbe Dialog den Ergebnisbericht (Zähler, Bytes,
     Fehlerliste) mit „Schließen“; bei `library_changed` wird die Bibliothek
     über den bestehenden Refresh-/Filter-Callback aktualisiert. Größen werden
     wie in der App üblich (KB/MB) formatiert.

8. **Doku und Tests.**
   Neue Tests `tests/test_maintenance.py` decken Scan, jede Aktion,
   Standardauswahl, Zusatzbestätigung (UI), Fehlertoleranz, Idempotenz,
   Symlink-Schutz (auf Windows bei fehlender Berechtigung übersprungen) und
   Kollisionen ab. Bestehende Tests für `delete`/`sync` werden um Cache-Pflege
   ergänzt; UI-Smoke prüft Import/Builder des Dialogs. README (Bedienung +
   GUI-Prüfpunkt), KONZEPT.md (Umsetzungsstand/Entscheidung), todos.md (Todo 25)
   werden fortgeschrieben.

## Risks / Trade-offs

- **[Risiko] Vollprüfung aller EPUBs kostet Zeit (ca. 2 s bei ~1.000 Büchern)**
  → Scan und Aktionen laufen im Worker-Thread; Dialog zeigt Ladezustand, keine
  Blockade der UI. Bei sehr großen Beständen bleibt der Scan linear und
  abbrechbar durch Schließen nur vor/nach dem Lauf (während des Laufs gesperrt).
- **[Risiko] SQLite-Verbindung nicht thread-sicher** → Vorschau nutzt eine
  Momentaufnahme im UI-Thread, Lauf öffnet eine eigene Verbindung im
  Worker-Thread und schließt sie; danach lädt die UI über ihre Verbindung neu.
- **[Risiko] Löschen abgeleiteter Dateien könnte bei parallelen Vorgängen
  falsche Dateien treffen** → Aktionen prüfen Referenzen/Dateien erneut zum
  Ausführungszeitpunkt, arbeiten nur unterhalb der erwarteten Wurzeln und
  ignorieren Symlinks; modaler Dialog + Betriebs-Flag verhindern parallele
  Datenoperationen.
- **[Risiko] Papierkorb-Leerung ist endgültig** → standardmäßig aus, nur per
  Checkbox plus zusätzlicher Bestätigung; Löschen/Start/Sync leeren nie.
- **[Risiko] Cover-Reparatur bei defekter/fehlender EPUB** → Fehler je Eintrag
  sammeln und im Bericht nennen; übrige Bücher werden verarbeitet, ungültige
  `cover_path`-Ziele werden nicht beschrieben.
- **[Risiko] Windows-Symlink-Tests** → Tests erzeugen Symlinks nur, wenn
  `os.symlink` verfügbar ist, sonst `SkipTest`; die Sicherheitslogik bleibt
  plattformneutral.

## Migration Plan

1. Gemeinsame Ablage-Helfer einführen (`storage.py`), `Reader`/`Library`
   umstellen und bestehende Tests grün halten.
2. Prävention in `Library.delete()`/`sync()` samt Tests umsetzen.
3. Wartungskern `maintenance.py` mit Scan/Aktionen/Ergebnis und Tests bauen.
4. Wartungsdialog + AppBar-Einstieg + Betriebs-Flag integrieren, UI-Tests/Smoke
   ergänzen.
5. Docs/Todo aktualisieren, vollständiger Test- und Ruff-Lauf, danach Review
   und Archivierung des Changes.

**Rollback:** Die Änderungen sind additiv (neue Module, optionale Bereinigung
beim Löschen/Sync). Ein Revert stellt das bisherige Verhalten wieder her; es
gibt keine Schema- oder Backup-Format-Migration. Bereits bereinigte
Cache-Dateien werden bei Bedarf aus den EPUBs neu erzeugt.
