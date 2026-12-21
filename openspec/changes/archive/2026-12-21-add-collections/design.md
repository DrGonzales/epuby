# Design

## Context

Siehe `proposal.md` (Why/What) sowie die Deltas unter `specs/collections`,
`specs/search-filter` und `specs/ui-library`. Relevanter Ist-Stand:

- `epuby/db/schema.sql` wird bei jedem `Repository`-Start idempotent per
  `executescript` ausgeführt; `_migrate()` ergänzt bisher nur fehlende Spalten.
  `PRAGMA foreign_keys=ON` ist gesetzt. `Library.sync()` löscht fehlende Dateien
  über `Repository.delete_book()`. Backup/Restore sichert die komplette SQLite-DB
  per Backup-API; das Manifest bleibt unverändert.
- `Repository._where`/`_query_filtered` bauen Suche und Filter zentral für
  `list_books`, `author_counts`, `language_counts` und `count_matching`; Autoren-
  und Sprachzähler berücksichtigen bereits Suchtext und den jeweils anderen
  Filter. `Library.books()` reicht die Filter durch.
- `LibraryView` hält Filter im `state` (`query`, `author`, `language`, `sort`)
  und baut das Raster in `refresh()` neu; die Auswahl ist eine ID-Menge mit Anker
  und bleibt über Filterwechsel erhalten. `_context_books(b)` löst den
  Kontextmenü-Scope dynamisch beim Klick auf (Auswahl, falls das angeklickte
  Buch dazugehört, sonst Einzelbuch). `book_context_menu` nimmt Callbacks für
  Export/Löschen/Bearbeiten entgegen und trennt Primär-/Sekundärtap.
- Dialoge laufen über `page.show_dialog(...)`; `handle_dialog_escape` schließt
  den obersten modalen Dialog (eigener Callback über `data["esc"]` möglich).
  Komplexe Dialoge liegen als eigene Module unter `epuby/ui/components/`
  (Vorbild `author_rename.py`). GUI ist headless nicht startbar; Tests nutzen
  Stub-Pages und rufen Handler direkt auf.

## Goals / Non-Goals

**Goals:**

- Dauerhafte, von Tags/Serie getrennte many-to-many-Sammlungen mit sauberem
  Cascade-Verhalten (Buch löschen entfernt nur Zuordnungen; Sammlung löschen
  entfernt nur Zuordnungen).
- Framework-freie CRUD-/Filterlogik im Repository, UI nur in `epuby/ui`.
- Zuordnung für Einzelbuch und Mehrfachauswahl über das bestehende Kontextmenü
  mit unverändertem Scope- und Auswahlverhalten.
- Verwaltungsdialog, Toolbar-Filter mit Zählern und Detailanzeige.

**Non-Goals:**

- Keine Änderungen an EPUB-Dateien, Metadatenfeldern, FTS5-Index, Tags/Serie oder
  Backup-Format.
- Keine Hierarchien, Sortierung/Reihenfolge innerhalb einer Sammlung, smarte
  Regeln oder automatische Zuordnung.
- Keine Sammlungsspalte in Export-Dateinamen, kein eigener Sammlungs-Screen.
- Keine neuen Tastenkürzel; `Esc`/Fokusverhalten der bestehenden Dialoge bleibt.

## Decisions

### 1. Datenmodell und Migration (`epuby/db/schema.sql`)

```sql
CREATE TABLE IF NOT EXISTS collections (
    id         INTEGER PRIMARY KEY,
    name       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS book_collections (
    book_id       INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    collection_id INTEGER NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
    added_at      TEXT DEFAULT (datetime('now')),
    PRIMARY KEY (book_id, collection_id)
);
CREATE INDEX IF NOT EXISTS idx_book_collections_collection
    ON book_collections(collection_id);
```

- Keine Spalte in `books`: Sammlungen sind eine reine Zuordnungstabelle und
  damit klar von Tags/Serie getrennt; `books`-Trigger/FTS bleiben unberührt.
- `PRIMARY KEY (book_id, collection_id)` verhindert Dubletten; `ON DELETE CASCADE`
  auf beiden Fremdschlüsseln liefert das geforderte Verhalten. `PRAGMA
  foreign_keys=ON` ist bereits aktiv; Tests sichern beide Löschpfade ab.
- Bestehende DBs und alte Backups erhalten die Tabellen automatisch beim
  nächsten `Repository`-Start, weil `schema.sql` idempotent ausgeführt wird –
  keine gesonderte Spaltenmigration nötig. Der Index beschleunigt Filter und
  Zähler nach Sammlung.
- Namensregeln: trimmen, leere Namen ablehnen, Unicode-casefold-Vergleich gegen
  alle vorhandenen Namen (zusätzlich zur `NOCASE`-Eindeutigkeit der DB), Anzeige
  alphabetisch nach `name COLLATE NOCASE, name`. Validierung passiert im
  Repository, damit UI und Tests dieselben Regeln nutzen.

### 2. Repository-API, Filter und Zähler (`epuby/db/repository.py`)

- Methoden:
  - `list_collections() -> list[dict]` (id, name, count) bzw.
    `collection_counts(query="", author="", language="") -> list[tuple[int, str, int]]`
    für den Filter; `create_collection(name) -> int`,
    `rename_collection(collection_id, name) -> bool`, `delete_collection(id)`,
  - `add_books_to_collection(collection_id, book_ids) -> int` (Anzahl neu
    angelegter Zuordnungen; `INSERT OR IGNORE`),
    `remove_books_from_collection(collection_id, book_ids) -> int`,
  - `collection_book_ids(collection_id) -> set[int]`,
    `collections_for_book(book_id) -> list[str]`.
  - Leere/doppelte/fehlende Namen lösen `ValueError` mit deutscher Meldung aus;
    die UI fängt sie ab und zeigt sie im Dialog. Ein Umbenennen auf den eigenen
    Namen ist folgenlos erfolgreich.
- Filter: `_where`/`_query_filtered` erhalten einen optionalen
  `collection_id: int | None = None` und ergänzen
  `b.id IN (SELECT book_id FROM book_collections WHERE collection_id = ?)`.
  `list_books`, `count_matching`, `author_counts` und `language_counts` bekommen
  den Parameter mit Default `None`, damit bestehende Aufrufer und Tests
  unverändert bleiben. `Library.books()` reicht ihn an `list_books` durch.
- Zähler-Semantik (analog zu den bestehenden Facetten):
  - Sammlungs-Dropdown: `collection_counts(query, author, language)` zählt je
    Sammlung passende Bücher ohne den Sammlungsfilter selbst; „Alle“ ist
    `count_matching(query, author, language)`.
  - Autoren-/Sprachzähler berücksichtigen zusätzlich den aktiven
    Sammlungsfilter (jeweils alle anderen Filter außer dem eigenen).
  - Bücher in mehreren Sammlungen werden pro Sammlung einmal gezählt; die
    `IN`-Subquery verhindert doppelte Zeilen in der Buchliste.
- Löschen von Büchern über `delete_book`/`sync` profitiert von der Cascade; es
  sind keine manuellen Aufräumupdates nötig.

### 3. UI-Komponenten und Abläufe (`epuby/ui/components/collections.py`)

- Neues Modul mit zwei Funktionen (Callback `on_changed`, um Filter/Ansicht der
  Bibliothek zu aktualisieren):
  - `open_assign_collections_dialog(ctx, books, on_changed)`: öffnet den Dialog
    „Zu Sammlung hinzufügen …“ für die übergebenen Bücher. Je Sammlung eine
    Zeile mit Name, Bücheranzahl, Status („alle zugeordnet“ / „teilweise
    zugeordnet“ / „nicht zugeordnet“) sowie Schaltflächen „Hinzufügen“ und
    „Entfernen“; die Schaltflächen sind deaktiviert, wenn bereits alle bzw.
    keines der Bücher zugeordnet ist. Aktionen wirken sofort auf alle Bücher des
    Umfangs, aktualisieren Status/Anzahl in der Zeile und rufen `on_changed` auf.
    Ohne Sammlungen erscheint ein Hinweis auf „Sammlungen verwalten …“; Schließen
    ruft `on_changed` und fokussiert die Modifier zurück. Bewusst keine
    Checkbox-/Tristate-Logik: explizite Aktionen sind eindeutig und einfacher
    testbar.
  - `open_manage_collections_dialog(ctx, on_changed)`: Dialog „Sammlungen
    verwalten …“ mit Eingabefeld + „Anlegen“, Liste aller Sammlungen samt
    Bücheranzahl sowie Aktionen „Umbenennen“ (kleiner Folgedialog mit
    vorausgefülltem Namen) und „Löschen“ (Bestätigungsdialog, der nennt, dass nur
    Zuordnungen entfernt und keine Bücher gelöscht werden). Validierungsfehler
    erscheinen im Dialog; nach jeder Änderung wird die Liste neu gezeichnet und
    `on_changed` aufgerufen. `data["esc"]`-Callbacks bzw. Standard-`pop_dialog`
    halten `Esc` kompatibel; der oberste Dialog wird zuerst geschlossen.
- `epuby/ui/components/context_menu.py`: neuer Parameter `on_collect:
  Callable[[Book], None]` und Menüeintrag „Zu Sammlung hinzufügen …“ (Icon
  `ft.Icons.COLLECTIONS_BOOKMARK`) in der Nähe von „Metadaten bearbeiten …“.
  Der Eintrag ruft `on_collect(book)`; die Scope-Auflösung bleibt im Aufrufer.
- `LibraryView`:
  - `_menu_for` übergibt `on_collect=lambda book:
    self._assign_collections(self._context_books(b))` (Scope wird beim Klick
    aus der aktuellen Auswahl aufgelöst, Rechtsklick bleibt auswahlneutral).
  - `_assign_collections(books)` und `_open_collections_dialog()` setzen
    Modifier zurück, öffnen den jeweiligen Dialog und aktualisieren über
    `on_changed` (`refresh_filters`, `refresh`; bei gelöschter aktiver Sammlung
    Filter auf „Alle“ zurücksetzen) sowie `focus_modifiers` nach dem Schließen.
- `epuby/ui/views/detail.py`: Info-Zeile „Sammlungen“ ergänzt
  `collections_for_book(b.id)` als schreibgeschützten Text (kommagetrennt oder
  „–“). Keine Editierbarkeit in der Detailansicht; Zuordnung erfolgt über das
  Kontextmenü.

### 4. Toolbar, Sammlungsfilter und Zustand (`epuby/ui/views/library.py`)

- `state["collection"] = ""` (leer = alle; sonst String der Sammlungs-ID, passend
  zu Flet-Dropdown-Werten). `_shown_books()` und `count_matching`/Zähleraufrufe
  übergeben die geparste ID; ungültige/entfernte IDs werden vor der Abfrage auf
  `""` normalisiert.
- Toolbar erhält `self.collection_dd` (Label „Sammlung“, Optionen „Alle (n)“ und
  „Name (n)“, Wert = Sammlungs-ID) sowie einen IconButton
  `self.collections_btn` (Tooltip „Sammlungen verwalten …“). Wegen der
  Mindestbreite 960 px werden die Dropdown-Breiten kompakt gewählt (Sammlung
  ~170 px, Autor ~170 px, Sprache ~130 px, Sortierung ~150 px, Suchfeld bleibt
  `expand=True`); der manuelle GUI-Check prüft die Toolbar bei Mindestbreite.
- `refresh_filters()` aktualisiert Sammlungs-, Autoren- und Sprach-Dropdown mit
  den oben beschriebenen Scopes. Existiert die aktive Sammlung nicht mehr, wird
  `state["collection"] = ""` gesetzt. Nach Umbenennung bleibt die ID gewählt und
  das Label zeigt den neuen Namen.
- Auswahl/Anker bleiben unverändert über Filter- und Zuordnungswechsel erhalten;
  `refresh()` pruned weiterhin nur gelöschte Bücher. Bestehende selektions-
  gezielte Updates, Gesten und Kontextmenü-Scope-Regel werden nicht umgebaut.

### 5. Tests und Kompatibilität

- `tests/test_epuby.py`: Repository-CRUD, Namensvalidierung inkl. Umlaut-
  casefold, many-to-many, Idempotenz, Cascade für Buch- und Sammlungslöschung,
  kombinierte Filter/Zähler, Bibliotheks-Weiterleitung, alte DB ohne Sammlungs-
  tabellen.
- `tests/test_ui_smoke.py`: Kontextmenü-Eintrag und Scope (Einzelbuch,
  Mehrfachauswahl, nicht ausgewähltes Buch), Zuordnungsdialog-Status/Aktionen/
  leere Liste, Verwaltungsdialog anlegen/umbenennen/löschen/Validierung,
  Toolbar-Dropdown mit Zählern/Kombination/0-Treffer/Umbenennen/Löschen,
  Detailanzeige, Esc/Fokus.
- `tests/test_backup.py`: Sicherung/Wiederherstellung erhält Sammlungen und
  Zuordnungen automatisch über den DB-Snapshot.
- Alle neuen Repository-Parameter sind optional; bestehende Tests bleiben gültig.
  Keine neuen Abhängigkeiten, keine Flet-API außerhalb der installierten 1.1.4.

## Risks / Trade-offs

- **Toolbar wird bei 960 px enger** → kompakte Breiten, Suchfeld bleibt
  flexibel; manueller GUI-Prüfpunkt bei Mindestbreite. Falls nötig, bricht die
  Toolbar nicht um, sondern die Filterbreiten werden weiter reduziert.
- **Unicode-Groß-/Kleinschreibung vs. SQLite `NOCASE`** → Validierung
  casefold-basiert in Python vor dem Schreiben; `NOCASE` bleibt als zusätzliche
  DB-Absicherung. Tests decken „Urlaub“/„urlaub“ und Umlaute ab.
- **Cascade nur mit aktivem `foreign_keys`** → ist im Repository gesetzt; Tests
  prüfen Löschen von Buch und Sammlung inklusive erhaltener Restdaten.
- **Modaler Dialog über Bibliothek** → Änderungen werden im Dialog gespiegelt;
  `on_changed` aktualisiert Filter/Ansicht, nach dem Schließen wird der
  Modifier-Fokus wiederhergestellt. `Esc` schließt verschachtelte Dialoge über
  den bestehenden Handler.
- **Bestehende Auswahl-/Filterlogik regressieren** → keine Änderungen an
  `selection.py`, Gesten oder gezielten Kachel-Updates; vollständiger Testlauf
  und Smoke-Tests für Auswahl-Erhalt über Filter-/Zuordnungswechsel.

## Migration Plan

1. `schema.sql` um die beiden Tabellen und den Index ergänzen; `Repository`
   erzeugt sie beim nächsten Start in bestehenden DBs und nach Restore alter
   Sicherungen automatisch.
2. Rollback: Code-Commit zurücknehmen; die zusätzlichen Tabellen bleiben
   unschädlich und werden von älterem Code ignoriert (keine Änderung an
   bestehenden Tabellen/Spalten).
