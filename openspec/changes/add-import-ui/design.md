# Design: add-import-ui

## Context

Siehe `proposal.md` – Warum. Vorhanden: `import_epubs.py` (CLI, kopiert nach
`archive/` mit `build_filename` + Nummerierung, skippt über `metadata.json`),
`Library.sync` (indiziert Archiv, berechnet SHA-256), `sha256_of()` in
`epuby/core/library.py`, `FilePicker.get_directory_path()`. Die SQLite-Verbindung
ist thread-gebunden (Erfahrung aus dem Massen-Export): DB-Zugriffe bleiben im
UI-Thread, Datei-I/O darf in `asyncio.to_thread`.

## Goals / Non-Goals

**Goals:**
- Import-Logik framework-unabhängig im Core, headless testbar
- Inhaltsgleiche Dateien zuverlässig erkennen (auch im selben Lauf)
- Kein Datenverlust: Quelle bleibt, Ziel wird nie überschrieben
- UI bleibt während des Kopierens responsiv

**Non-Goals:**
- Umbau des CLI (`import_epubs.py` bleibt unverändert nutzbar)
- Drag & Drop, rekursive Ordner, Watcher
- Dubletten über ISBN/Titel (nur Inhalt/SHA-256)
- Verschieben oder Löschen der Quelldateien

## Decisions

1. **Worker-sichere Trennung wie beim Export.** `Repository.file_hashes()`
   liefert die vorhandenen Hashes im UI-Thread. `Library.import_books(source,
   known_hashes)` liest Metadaten, prüft Hashes und kopiert – ohne DB-Zugriff –
   im Worker; danach ruft die UI `Library.sync()` im UI-Thread auf, das die
   neuen Bücher indiziert (Metadaten, Cover, FTS).
   *Alternativen:* kompletter Import im Worker (sqlite3-Fehler), alles synchron
   (blockiert bei großen Dateien).

2. **Dubletten über SHA-256, nicht Dateinamen.** Gehasht wird die Quelldatei;
   verglichen mit `books.file_hash` (Bestand) und einem `set` der bereits
   kopierten Hashes im Batch. Dateiname/`metadata.json` des CLI sind für die UI
   irrelevant. Gleichnamige, aber inhaltlich andere Bücher sind keine Dubletten
   und werden über `_unique_path` nummeriert.
   *Alternative:* Vergleich über Original-Dateiname (CLI) – verpasst umbenannte
   Kopien.

3. **Kopieren mit `shutil.copy2`.** Zeitstempel bleiben erhalten, die Quelle
   wird nicht angefasst; Zielname `build_filename(meta)`, Kollisionen über das
   vorhandene `_unique_path`. Metadaten gehen nicht ins EPUB zurück
   (harte Entscheidung).

4. **UI-Aktion in der AppBar.** Button „Importieren“ (Icon `UPLOAD_FILE`) neben
   Auswahl-/Ansichts-Button; `get_directory_path(dialog_title, initial_directory)`
   startet im zuletzt genutzten Ordner (Default: `~/epuby/import`, falls
   vorhanden, sonst Home). Fortschrittstext in der Statuszeile
   („Importiere N Dateien …“), Ergebnis-Snack mit Zählern; danach
   `refresh_filters()` + `refresh()`.
   *Alternative:* Import nur im Detail-Dialog – zu versteckt für einen
   Sammlungs-Workflow.

5. **Ergebnis-Dict statt Exceptions.** `import_books` fängt Fehler pro Datei
   (BadZipFile, fehlende OPF, OSError) und liefert
   `{"imported": [...], "duplicates": [...], "failed": [(name, fehler)]}`.
   Ein kaputtes EPUB bricht den Lauf nicht ab.

## Risks / Trade-offs

- **Hash über jede Datei kostet Zeit** (ganze EPUB lesen) → Import läuft im
  Worker mit Statuszeile; bei sehr großen Sammlungen bleibt die UI bedienbar.
- **Große Ordner erzeugen viele Kopien in kurzer Zeit** → pro Datei
  Fehlerbehandlung; Abbruch lässt bereits importierte Bücher gültig (Sync beim
  nächsten Start/Refresh).
- **Doppelte Editionen mit anderem Inhalt werden importiert** → bewusst:
  SHA-256 erkennt nur identische Dateien; inhaltliche Dubletten bleiben
  Nutzerentscheidung.
- **Quelle und Ziel auf demselben Ordner** → Kopie in sich selbst wird durch
  Zielname/Archiv-Prüfung vermieden; falls Quelle = Archiv, sind alle Dateien
  Dubletten und werden übersprungen.

## Migration Plan

Keine Schema- oder Datenmigration. Neue Funktionen sind additiv; Rollback =
Button und Core-Funktionen entfernen, Archiv/DB bleiben unverändert.
