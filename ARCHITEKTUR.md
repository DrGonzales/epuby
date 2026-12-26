# Architekturübersicht

Stand: 22.12.2026 · Entscheidungen und Historie: [`KONZEPT.md`](KONZEPT.md) ·
Specs: [`openspec/specs/`](openspec/specs/) · Offene Aufgaben: [`todos.md`](todos.md)

epuby ist eine lokale Desktop-App (single-user, keine Cloud): Flet 1.1.4 für die UI,
SQLite/FTS5 für Metadaten und Volltextsuche, das Dateisystem als Quelle der Wahrheit
für EPUBs. Die Kernlogik ist framework-unabhängig, damit die UI-Schicht austauschbar bleibt.

**Harte Entscheidungen:** Metadaten-Änderungen nur in der DB (EPUB-Dateien bleiben
unverändert) · Archiv = Quelle der Wahrheit · Export = Kopie · Löschen = Rückfrage +
Papierkorb `.trash/` · Daten und Konfiguration liegen außerhalb der Binary.

---

## 1. Schichtenarchitektur

```mermaid
flowchart TB
    subgraph Entry["Einstieg"]
        START["epuby / python epuby.py / python -m epuby<br/>epuby/__main__.py → ui/app/cli.py:run()"]
    end

    subgraph UI["UI-Schicht · Flet 1.1.4 (framework-abhängig)"]
        APP["ui/app/<br/>application · backup · cli · keyboard · window"]
        CTX["ui/context.py<br/>AppContext: page, lib, cfg, FilePicker, Snack"]
        VIEWS["ui/views/<br/>library · detail · reader"]
        COMP["ui/components/<br/>books · context_menu · collections · author_rename ·<br/>about · shortcuts · splash · modifiers"]
        HELP["ui/selection.py · ui/pagination.py · ui/shortcuts/ · ui/theme.py"]
    end

    subgraph CORE["Core-Schicht · framework-frei"]
        LIB["core/library/<br/>Book, Library: Sync, Import, Export, Löschen"]
        EPUB["core/epub.py<br/>OPF-Metadaten, Cover-Extraktion"]
        READ["core/reader.py<br/>Spine/TOC → Markdown-Cache"]
        CFG["core/config.py<br/>TOML-Pfade, Alt-Daten-Migration"]
        BAK["core/backup/<br/>models · manifest · archive · restore"]
        AUX["core/authors.py · core/languages.py · core/naming.py ·<br/>core/window.py · core/runtime.py · core/version.py"]
    end

    subgraph DB["Datenbank-Schicht"]
        REPO["db/repository/<br/>Base + Mixins: CRUD, FTS5, Facetten, Sammlungen, Settings"]
        SCHEMA["db/schema.sql<br/>Tabellen, Trigger, Indizes"]
    end

    subgraph FS["Dateisystem · ~/epuby/ (oder portabel per epuby.toml)"]
        DBDIR["db/library.db · db/covers/ · db/reader/"]
        ARCH["archive/ · archive/.trash/<br/>EPUBs = Quelle der Wahrheit"]
        EXP["export/ · Zielordner (Kopien)"]
        CONF["config.toml / epuby.toml"]
    end

    START --> APP
    APP --> VIEWS
    APP --> COMP
    APP --> CTX
    VIEWS --> HELP
    VIEWS --> COMP
    VIEWS --> CTX
    COMP --> CTX
    CTX --> LIB
    APP --> BAK
    VIEWS --> READ
    LIB --> EPUB
    LIB --> REPO
    LIB --> CFG
    READ --> EPUB
    BAK --> CFG
    BAK --> DBDIR
    BAK --> ARCH
    REPO --> SCHEMA
    REPO --> DBDIR
    LIB --> ARCH
    LIB --> EXP
    CFG --> CONF
```

Abhängigkeiten zeigen ausschließlich nach unten: `ui` → `core`/`db`, `core` → `db`,
keine Rückrichtung. Datei-I/O für Import, Export und Backup läuft im Worker-Thread
(`asyncio.to_thread`), UI-Updates im UI-Thread.

---

## 2. Modul-Abhängigkeiten (Importgraph)

```mermaid
flowchart LR
    subgraph U["ui"]
        UAPP["app/"]
        UVIEW["views/*"]
        UCOMP["components/*"]
        UBASE["context.py · selection.py · pagination.py · shortcuts/ · theme.py"]
    end

    subgraph C["core"]
        LIB["library/"]
        EPUB["epub.py"]
        READ["reader.py"]
        CFG["config.py"]
        BAK["backup/"]
        AUTH["authors.py"]
        LANG["languages.py"]
        NAM["naming.py"]
        WIN["window.py"]
        RUNT["runtime.py"]
        VER["version.py"]
    end

    subgraph D["db"]
        REPO["repository/"]
    end

    UAPP --> LIB --> REPO
    UAPP --> BAK --> CFG
    UAPP --> RUNT
    UAPP --> WIN
    UCOMP --> UBASE
    UVIEW --> UBASE
    UVIEW --> UCOMP
    UBASE --> LIB
    UBASE --> CFG
    UVIEW --> READ --> EPUB
    UVIEW --> AUTH
    UCOMP --> AUTH
    UCOMP --> VER

    LIB --> EPUB
    LIB --> NAM
    LIB --> AUTH
    LIB --> CFG
    REPO --> AUTH
    REPO --> LANG
    WIN -. "liest/schreibt settings über Repository" .-> REPO
```

### Paketaufteilung ehemals großer Module

Große Module sind als Pakete mit schmalen, fachlich kohäsiven Dateien organisiert.
Die `__init__.py` erhalten die öffentlichen Symbole und Re-Exports stabil:

- `ui/app/` – `application.py` (Fenster/Theme/AppBar), `cli.py` (Start & `-backup`/`-restore`), `backup.py` (Sicherungsaktionen), `keyboard.py`, `window.py`, `formatting.py`
- `ui/views/library/` – `view.py` (Fassade), `layout.py`, `selection.py`, `importing.py`, `common.py`, `actions/` (Export, Verwaltung, Bearbeitung, Löschen)
- `ui/views/reader/` – `view.py` (Fassade), `layout.py`, `appearance.py`, `zen.py`, `reading.py`, `styles.py`, `constants.py`, `external.py`, `common.py`
- `ui/views/detail/` – `view.py` (Ablauf), `form.py` (Formularbausteine), `formatting.py`
- `ui/components/maintenance/` – `flow.py` (Dialogablauf), `preview.py` (Vorschau), `report.py` (Bericht), `categories.py`, `text.py`, `dialogs.py`
- `ui/components/collections/` – `assign.py`, `manage.py`, `helpers.py`
- `ui/shortcuts/` – `keys.py` (Normalisierung/Matching), `dialogs.py` (Dialogschutz), `definitions.py` (Keymaps)
- `core/library/` – `service.py` (Fassade), `edits.py`, `book.py`, `importing.py`, `exporting.py`, `sync.py`, `cache.py`
- `core/maintenance/` – `models.py`, `fs.py`, `scan.py` (read-only), `actions.py`, `runner.py`
- `core/backup/` – `models.py`, `manifest.py`, `archive.py`, `restore.py`
- `db/repository/` – `base.py`, `codec.py`, `service.py` und fachliche Mixins `books.py`, `collections.py`, `search.py`, `settings.py`

---

## 3. Startsequenz & CLI-Zweige

```mermaid
sequenceDiagram
    autonumber
    participant CLI as epuby (run)
    participant CFG as core.config
    participant APP as ui.app.main
    participant LIB as core.library.Library
    participant REPO as db.repository.Repository
    participant FS as Archiv / Cover-Cache
    participant VIEW as ui.views.LibraryView

    CLI->>CLI: restore_system_library_path() (Frozen-App: libstdc++)
    CLI->>CFG: load_config() (EPUBY_CONFIG → epuby.toml → ~/epuby/config.toml)
    alt -backup / -restore
        CLI->>CLI: core.backup.create_backup / restore_backup (headless, ohne GUI)
    else Desktop-App
        CLI->>APP: ft.run(main, assets_dir=db_dir)
        APP->>CFG: migrate_legacy_data(cfg) (einmalig, idempotent)
        APP->>LIB: Library(config=cfg)
        LIB->>REPO: schema.sql anwenden, library.db öffnen
        APP->>LIB: sync()
        LIB->>FS: archive/ scannen (Größe/mtime + SHA-256), Cover extrahieren
        LIB->>REPO: neue/geänderte Bücher upserten, verschwundene entfernen
        APP->>VIEW: AppContext, apply_window_size(), LibraryView aufbauen
        APP->>VIEW: refresh() (FTS5/Filter), set_app_icon(), show_splash()
    end
```

Konfigurationsreihenfolge: `EPUBY_CONFIG` → `<Projekt>/epuby.toml` (portabel) →
`~/epuby/config.toml` (Default, wird bei Erststart kommentiert angelegt).

---

## 4. Datenmodell (SQLite + FTS5)

```mermaid
erDiagram
    books ||--o{ book_collections : "zugeordnet"
    collections ||--o{ book_collections : "enthält"
    books ||--o| reading_positions : "Leseposition"
    books ||..|| books_fts : "Trigger-synchron (content=books, rowid=id)"

    books {
        INTEGER id PK
        TEXT title
        TEXT sort_title
        TEXT authors "JSON-Liste"
        TEXT author_sort
        TEXT series
        REAL series_index
        TEXT language
        TEXT publisher "JSON-Liste"
        TEXT pubdate
        TEXT identifiers "JSON"
        TEXT tags "JSON-Liste"
        TEXT description
        INTEGER rating
        TEXT file_path UK "relativ zum Archiv"
        TEXT file_hash "SHA-256, idx_books_hash"
        INTEGER file_size
        REAL file_mtime
        TEXT cover_path "relativ zum db-Ordner"
        TEXT last_exported_at "UTC, letzter Export"
        TEXT added_at
        TEXT updated_at
    }
    books_fts {
        TEXT title
        TEXT authors
        TEXT series
        TEXT publisher
        TEXT description
        TEXT tags
    }
    settings {
        TEXT key PK
        TEXT value
    }
    collections {
        INTEGER id PK
        TEXT name UK "casefold eindeutig"
        TEXT created_at
    }
    book_collections {
        INTEGER book_id PK, FK
        INTEGER collection_id PK, FK
        TEXT added_at
    }
    reading_positions {
        INTEGER book_id PK, FK
        INTEGER chapter
        INTEGER page
        REAL scroll_offset "Altdaten, nicht mehr beschrieben"
        TEXT updated_at
    }
```

`books_fts` ist eine virtuelle FTS5-Tabelle; `AFTER INSERT/UPDATE/DELETE`-Trigger halten
sie synchron. `book_collections` und `reading_positions` löschen per `ON DELETE CASCADE`
mit dem Buch. `settings` speichert u. a. `window.width`/`window.height`,
`reader.scheme`, Schriftgröße, Lesebreite und Temperatur.

---

## 5. Datenfluss & Buch-Lebenszyklus

```mermaid
flowchart LR
    SRC["Import-Ordner<br/>EPUBs (Quelle bleibt)"]
    ARCH["archive/<br/>Titel - Autor.epub<br/>Quelle der Wahrheit"]
    COV["db/covers/<br/>Cover-Cache"]
    DB[("library.db<br/>+ FTS5<br/>+ Sammlungen")]
    UI["LibraryView<br/>Suche · Facetten · Auswahl<br/>Kontextmenü · Detail"]
    READER["db/reader/<br/>Markdown + Assets"]
    VIEW["Reader-View<br/>Kapitel · Seiten · Schema · Zen"]
    EXP["export/ oder Zielordner<br/>Kopien"]
    TRASH["archive/.trash/<br/>Papierkorb"]

    SRC -->|"import_books(): kopieren,<br/>SHA-256-Dublette, build_filename"| ARCH
    ARCH -->|"extract_cover()"| COV
    ARCH -->|"sync(): Größe/mtime + Hash"| DB
    COV --> UI
    DB --> UI
    UI -->|"save_edits / save_edits_many / rename_author<br/>(nur DB, EPUB unverändert)"| DB
    ARCH -->|"EpubReader: Spine + TOC"| READER
    READER --> VIEW
    VIEW -->|"get/save_reading_position"| DB
    UI -->|"export / export_many → mark_exported"| EXP
    UI -->|"delete / delete_many (Rückfrage)"| TRASH
    UI -->|"delete_book (Cascade)"| DB
```

Sammlungen sind reine DB-Zuordnungen (`collections`, `book_collections`) – unabhängig
von Tags, Serie und EPUB-Metadaten. Gelöschte Bücher werden aus der DB entfernt, die
EPUB-Datei liegt wiederherstellbar in `.trash/` und wird vom Sync ignoriert.

---

## 6. Backup & Restore

```mermaid
flowchart LR
    CFG["config.toml"]
    DB[("library.db<br/>SQLite-Backup-API")]
    COV["db/covers/"]
    ARCH["archive/ (ohne .trash/)"]
    ZIP["epuby-backup-*.zip<br/>manifest.json + DB + Cover + EPUBs"]
    UI["AppBar-Sicherungsmenü<br/>oder CLI -backup / -restore"]

    UI -->|"create_backup()"| DB
    UI -->|"create_backup()"| COV
    UI -->|"create_backup()"| ARCH
    CFG -. "nur Referenz im Manifest,<br/>wird nicht überschrieben" .-> ZIP
    DB --> ZIP
    COV --> ZIP
    ARCH --> ZIP
    ZIP -->|"inspect_backup(): Manifest/DB prüfen<br/>→ Bestätigung → restore_backup()"| DB
    ZIP --> COV
    ZIP --> ARCH
    DB -->|"Reload ohne Neustart<br/>(LibraryView / ctx.lib ersetzen)"| UI
```

Der Reader-Cache (`db/reader/`) ist nicht im ZIP enthalten und wird bei Bedarf neu
erzeugt; die lokale `.trash/` bleibt beim Restore erhalten.

---

## 7. Build, CI & Release

```mermaid
flowchart LR
    PUSH["Push main / PR"] --> CI[".github/workflows/ci.yml<br/>ruff check · ruff format --check<br/>unittest (ubuntu-22.04 + windows-latest)"]
    TAG["Tag vX.Y.Z"] --> CHK[".github/workflows/release.yml · check<br/>Tag == pyproject.version"]
    CHK -->|"Abbruch bei Abweichung"| ERR["kein Build"]
    CHK --> BUILD["Build-Matrix (Linux + Windows)<br/>unittest → scripts/build_desktop.py"]
    BUILD --> ASSETS["epuby-vX.Y.Z-linux-x86_64<br/>epuby-vX.Y.Z-windows-x86_64.exe"]
    ASSETS --> REL["GitHub Release<br/>Tag-Info + generiertes Changelog"]
```

Daten liegen bewusst außerhalb der gebauten Binary; `epuby/core/runtime.py` korrigiert
bei PyInstaller-Builds `LD_LIBRARY_PATH` (EGL/libstdc++-Befund auf Linux).
