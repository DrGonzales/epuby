# Design: add-selection-workflows

## Context

Motivation siehe proposal.md. Stand: UI modular in `epuby/ui/` (LibraryView,
components/books, detail/reader-Views), Kern in `epuby/core/library.py`
(export/delete mit `_unique_path`), DB in `epuby/db/` (schema.sql + Repository,
`CREATE TABLE IF NOT EXISTS`, FTS-Trigger). Flet 1.1.4 installiert; API-Check
vom 12.12.2026: `ft.ContextMenu` (secondary_items/secondary_trigger),
`GestureDetector.on_secondary_tap`, `FilePicker.get_directory_path()` und
`PopupMenuButton` sind vorhanden.

## Goals / Non-Goals

**Goals:**
- Auswahl als ID-Menge, robust über Refresh/Filter/Ansichtswechsel
- Massen-Operationen im Core (framework-unabhängig, unittest-bar)
- Kontextmenü mit nativer Flet-API, Fallback dokumentiert
- Schema-Migration idempotent und abwärtskompatibel

**Non-Goals:**
- Export-Historie (nur letzter Zeitpunkt), Namensschema-Templates
- Suchmaschinen-Konfiguration (später optional), Rubber-Band-/Shift-Range-Auswahl
- Parallele Export-Worker/Progress-Bar (einfacher Fortschrittstext reicht)

## Decisions

1. **Auswahl-Modus statt Dauer-Checkboxen.** `LibraryView.state` bekommt
   `select_mode: bool` und `selected: set[int]` (Buch-IDs). Toolbar-Button
   „Auswahl“ schaltet den Modus; Checkboxen erscheinen nur dann (Kachel:
   Overlay oben rechts auf dem Cover; Zeile: Row aus Checkbox + Cover als
   `leading`). Auswahl-Leiste (Anzahl, Exportieren, Bearbeiten, Löschen,
   Alle sichtbaren, Aufheben) ersetzt die Filter-Toolbar im Modus.
   *Alternativen:* Dauer-Checkboxen (visuelle Unruhe, widerspricht „luftig“);
   Ctrl-Klick ohne Modus (schlecht discoverbar). IDs statt Indizes, damit
   Suche/Filter/Sortierung die Auswahl nicht verfälschen; bei Refresh werden
   nicht mehr existierende IDs entfernt.

2. **Kontextmenü: natives `ft.ContextMenu`.** Kachel-/Zeileninhalt wird mit
   `ft.ContextMenu(secondary_items=[…], secondary_trigger=…)` gewrappt;
   Items: Exportieren…, Löschen…, Serie/Tags bearbeiten…, Internet-Suche:
   Titel / Autor (zwei Einträge – `PopupMenuItem` hat kein Untermenü). Aktions-Scope: angeklicktes Buch ∈ Auswahl →
   Aktion auf gesamte Auswahl, sonst nur dieses Buch (Auswahl bleibt
   unverändert). *Fallback*, falls die API in der Praxis hakt:
   `GestureDetector.on_secondary_tap` + `PopupMenuButton`/Overlay.
   API-Spike ist die erste UI-Task.

3. **Massen-Export im Core.** `Library.export_many(books, target_dir) ->
   dict` kopiert je Buch mit `suggested_filename()` + `_unique_path()`,
   fängt Fehler pro Buch ab (Ergebnis: exportiert/fehlgeschlagen + Pfade),
   setzt Zeitstempel nur bei Erfolg. UI: `FilePicker.get_directory_path()`,
   Kopieren läuft via `asyncio.to_thread` (UI bleibt responsiv), Ergebnis-Snack.
   Der Worker ruft `copy_books()` (ohne DB-Zugriff); `mark_exported()` läuft
   danach im UI-Thread, weil die SQLite-Verbindung thread-gebunden ist.
   *Alternative:* DB-Zugriff im Worker – verworfen (sqlite3 `check_same_thread`).

4. **`last_exported_at` als TEXT-Spalte (ISO).** `schema.sql` erhält die
   Spalte für neue DBs; `Repository.__init__` migriert bestehende DBs
   idempotent (`PRAGMA table_info(books)` → `ALTER TABLE books ADD COLUMN
   last_exported_at TEXT`). `WRITABLE` + `Book.last_exported` ergänzen;
   `repo.mark_exported(ids)` setzt `datetime('now')`. Anzeige als
   `info_row("Zuletzt exportiert", …)` in der Detailansicht („–“ wenn leer).
   *Alternative:* separate Export-Historientabelle – overkill für todo 13.

5. **Gruppen-Edit: nur ausgefüllte Felder, Tags ersetzen.** Dialog mit
   Serie + Tags; Vorbefüllung nur wenn alle ausgewählten Bücher denselben
   Wert haben, sonst leer. `Library.save_edits_many(ids, series: str | None,
   tags: list[str] | None)` wendet nur Nicht-None/Nicht-leere Felder an;
   Tags werden ersetzt (nicht gemergt) – vorhersagbar und im Spec-Szenario
   fixiert. *Alternative:* Tags anhängen – verworfen (schwer rückgängig).

6. **Mehrfach-Löschen:** eine Rückfrage mit Anzahl; `Library.delete_many(books)`
   ruft `delete()` je Buch (Papierkorb-Nummerierung existiert). UI poppt beide
   Dialoge, dann `on_changed()`.

7. **Internet-Suche:** `webbrowser.open("https://www.google.com/search?q=" +
   quote(query))`; zwei Menüpunkte: Titel (nur Titel) und Autor (nur Autor).
   Engine vorerst fix; Spec ist engine-neutral („System-Browser mit
   Suchanfrage“), spätere Konfiguration ändert keine Requirements.

## Risks / Trade-offs

- [ContextMenu-API jung/undokumentiert] → Spike als erste UI-Task; Fallback
  GestureDetector + PopupMenuButton ist vorbereitet (Decision 2).
- [Große Batches blockieren] → `asyncio.to_thread` für Export; Löschen/Edit
  sind DB-/Rename-Operationen und schnell; Fortschrittstext in der Statuszeile.
- [ALTER-Migration auf Produktiv-DB] → idempotent per PRAGMA-Guard; Test mit
  Alt-Schema-DB; Spalte ist additiv (alte Code-Version ignoriert sie).
- [Auswahl enthält inzwischen entfernte Bücher] → IDs bei jedem Refresh
  gegen die DB-Existenz prunen; Aktionen arbeiten auf frischen Book-Objekten.
- [Checkbox im GridView-Overlay fängt Klicks ab] → Checkbox stoppt Propagation
  nicht; `on_tap` der Kachel prüft `select_mode` (Toggle statt Detail-Dialog).

## Migration Plan

1. Schema: Spalte in `schema.sql` + ALTER-Guard in `Repository.__init__`
   (läuft beim nächsten App-Start automatisch, rollback-frei da additiv).
2. Core-Funktionen + Tests zuerst, dann UI (Auswahl → Export → Edit → Menü).
3. Alte Einstiege (`epuby`, `prototype.py`-Shim) bleiben unverändert nutzbar.
