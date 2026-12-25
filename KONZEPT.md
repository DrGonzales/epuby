# Konzept: EPUB-Bibliotheksverwaltung mit UI

Stand: 25.12.2026 · Ausgangspunkt: früheres CLI-Import-Skript (Import, Umbenennung, `metadata.json`; inzwischen entfernt)

## 1. Ziel & Anforderungen

Eine Desktop-App zur Verwaltung der EPUB-Sammlung:

| # | Anforderung | Details |
|---|-------------|---------|
| A1 | Suchen | Volltextsuche über Titel, Autor, Serie, Verlag, Beschreibung, Tags |
| A2 | Filtern | Nach Autor, Serie, Sprache, Jahr, Tags, Verlag; kombinierbar |
| A3 | Metadaten editieren | Titel, Autor(en), Serie, Tags, Beschreibung etc. bearbeiten |
| A4 | Export / Kopieren | Einzelne oder mehrere EPUBs an einen Zielort kopieren, optional mit Namensschema |
| A5 | Modernes Dark-Mode-Design | Dunkles Theme, klare Typografie, Cover-Ansicht |
| A6 | Eine ausführbare Datei | Ohne Python-Installation auf dem Zielrechner startbar |
| A7 | Import-Workflow | `import/` → `archive/` bleibt erhalten, bestehende `metadata.json` wird übernommen |

Nicht-funktional: Windows + Linux (macOS optional), single-user, lokale Daten, keine Cloud.

---

## 2. UI-Frameworks – Prüfung & Vergleich

### Option 1: Flet ⭐ Empfehlung

Flutter-Rendering, aber **100 % Python** – kein Dart/HTML nötig. Seit **14.09.2026 ist Flet 1.0 stabil** (Apache 2.0, Python ≥ 3.10).

- **Design/Dark Mode:** Material 3 (und Cupertino) out of the box. Dark Mode ist eine Zeile: `page.theme_mode = ft.ThemeMode.DARK`, umschaltbar zur Laufzeit. Akzentfarben, Cards, Navigation Drawer, Dialoge, Chips (für Tags/Filter) fertig vorhanden – moderner Look ohne CSS-Arbeit.
- **Tabellen/Listen:** `DataTable` vorhanden, für große Bibliotheken besser Listen-/Card-Grid mit Lazy Loading (Cover-Raster). Sortierung/Filterung in der App-Logik bzw. SQL.
- **Datei-Dialoge:** `FilePicker` (Export-Ziel wählen) und Drag & Drop für Import eingebaut.
- **Packaging:** `flet build windows|linux|macos` erzeugt ein **einzelnes Binary** (Windows/Linux) bzw. App-Bundle (macOS); Python 3.12–3.14 wird eingebettet. Kein separates PyInstaller-Wissen nötig.
- **Aufwand:** gering – deklarative Controls, async-Unterstützung.
- **Risiken:** 1.0 ist frisch (API seit 0.28 stark geändert → nur aktuelle Doku/Tutorials verwenden); Flutter-Engine macht das Binary größer (~60–100 MB); `flet build` lädt beim ersten Mal das Flutter-SDK herunter; sehr große Tabellen (>10k Zeilen sichtbar) brauchen Virtualisierung über Listen statt DataTable.
- **Lizenz:** Apache 2.0 – unproblematisch.

### Option 2: NiceGUI (Web-UI im Native-Fenster)

Python-Server (FastAPI) + Quasar/Vue-Komponenten, wahlweise im Browser oder als Desktop-Fenster (`ui.run(native=True)` via pywebview).

- **Design/Dark Mode:** `ui.dark_mode()` + Quasar-Komponenten, zusätzlich Tailwind-CSS für alles. Sehr modern, aber Look entsteht durch (etwas) CSS-Arbeit.
- **Tabellen:** `ui.table` (Quasar) ist exzellent: Sortierung, Pagination, Selection, Slots – ideal für A1/A2.
- **Packaging:** offiziell dokumentiert mit PyInstaller (`--onefile --windowed`, static assets via `--add-data`), auch als `nicegui-pack`. Funktioniert, ist aber friemeliger als `flet build`.
- **Abhängigkeiten auf Zielrechner:** Windows braucht **Edge WebView2** (auf Win10/11 i. d. R. vorhanden), Linux `webkit2gtk` – kein wirklich autarkes Binary.
- **Bonus:** App läuft unverändert auch im Browser → Zugriff vom Tablet/Handy im LAN möglich.
- **Aufwand:** gering–mittel; Web-Kenntnisse (CSS) von Vorteil.
- **Lizenz:** MIT.

### Option 3: PySide6 (Qt for Python) – der Klassiker

- **Design/Dark Mode:** nicht standardmäßig modern, aber mit **qt-material** (`apply_stylesheet(app, theme='dark_teal.xml')`), **pyqtdarktheme** (`qdarktheme.setup_theme()`, folgt OS-Theme) oder QDarkStyle sehr gut darkbar. QML/Qt Quick für wirklich moderne Optik möglich, aber deutlich mehr Aufwand.
- **Tabellen:** `QTableView` + Model ist der Goldstandard für große Datenmengen (virtualisiert, sortierbar, editierbar) – technisch am stärksten für A1–A3.
- **Packaging:** PyInstaller ausgereift (Hooks liegen bei), onefile möglich; Binary ~80–150 MB, onefile-Start etwas träge.
- **Aufwand:** mittel–hoch (Model/View-Konzept, Signals/Slots, mehr Boilerplate).
- **Lizenz:** LGPL – dynamisches Linken beim Bundeln okay, Pflichten beachten (oder kommerzielle Qt-Lizenz).
- **Wann wählen:** wenn maximale Robustheit/Performance bei zehntausenden Büchern und native Desktop-Integration wichtiger sind als schneller, moderner Look.

### Weitere Kandidaten (kurz geprüft, nicht empfohlen)

| Framework | Dark Mode | Packaging | Warum nicht erste Wahl |
|---|---|---|---|
| **CustomTkinter** | sehr gut, eingebaut | PyInstaller trivial, kleines Binary | Keine brauchbare Tabelle/DataGrid; für Bibliotheks-UI zu wenige Widgets |
| **Dear PyGui** | dunkel by default, GPU-gerendert | PyInstaller gut | Immediate-Mode-Look wirkt eher „Tool“ als „moderne App“; kleinere Community |
| **Kivy/KivyMD** | Material möglich | Desktop-Packaging umständlich | Fokus Mobile, Desktop-UX schwach |
| **Textual** | excellent dark TUI | gut | Terminal-UI, kein grafisches Cover-Grid |
| **Tauri/Electron + Python-Backend** | hervorragend | gut | Zwei Sprachen/Stacks – Anforderung „Python-UI“ verfehlt |

### Vergleichsmatrix

| Kriterium | Flet | NiceGUI | PySide6 |
|---|---|---|---|
| Moderner Look ab Werk | ★★★★★ | ★★★★ | ★★★ (mit Theme) |
| Dark Mode eingebaut | ★★★★★ | ★★★★★ | ★★★★ (Zusatzpaket) |
| Große Tabellen | ★★★ | ★★★★★ | ★★★★★ |
| Entwicklungsaufwand | gering | gering–mittel | mittel–hoch |
| Single-Exe-Aufwand | gering (`flet build`) | mittel (PyInstaller + Assets) | mittel (PyInstaller) |
| Zielrechner-Abhängigkeiten | keine | WebView2 / webkit2gtk | keine |
| Binary-Größe (geschätzt) | 60–100 MB | 30–60 MB | 80–150 MB |
| Reife/Stabilität | 1.0 seit 09/2026 | stabil, aktiv | sehr reif |
| Lizenz | Apache 2.0 | MIT | LGPL |

**Empfehlung:** **Flet** für das gewünschte „moderne Dark-Mode-Design mit minimalem Aufwand“ + echtes Single-Binary.
**Alternative A:** NiceGUI, falls Web-Technik bevorzugt wird oder die Tabelle das Zentrum der App bildet (und LAN-Zugriff ein Bonus ist).
**Alternative B:** PySide6, falls die Bibliothek sehr groß wird und maximale Tabellen-Power zählt.

---

## 3. Datenbank – Prüfung & Empfehlung

### Empfehlung: SQLite (Standardbibliothek `sqlite3`) + FTS5

- **Warum:** serverlos, eine Datei, in Python eingebaut (kein Extra-Packaging), für zehntausende Bücher mehr als schnell genug. **FTS5** (Volltextindex) ist in normalen Python-Builds enthalten → Suche über Titel/Autor/Beschreibung in Millisekunden. JSON1 für flexible Felder (Identifier, Tags).
- **Transaktionen** machen Import + Metadaten-Updates konsistent; Backup = eine Datei kopieren.
- Optional ORM: **SQLAlchemy 2.0** oder **peewee** – bei diesem Umfang reicht aber ein kleines Repository-Modul mit `sqlite3` direkt.

### Schema-Entwurf

```sql
CREATE TABLE books (
    id            INTEGER PRIMARY KEY,
    title         TEXT NOT NULL,
    sort_title    TEXT,
    authors       TEXT,            -- JSON-Liste: ["Oyamada, Hiroko"]
    author_sort   TEXT,
    series        TEXT,
    series_index  REAL,
    language      TEXT,
    publisher     TEXT,
    pubdate       TEXT,
    identifiers   TEXT,            -- JSON: [{"scheme":"ISBN","value":"..."}]
    tags          TEXT,            -- JSON-Liste
    description   TEXT,
    rating        INTEGER,         -- 0..5, manuell
    file_path     TEXT NOT NULL,   -- relativ zum Archiv
    file_hash     TEXT,            -- SHA-256, Duplikat-Erkennung
    file_size     INTEGER,
    cover_path    TEXT,            -- Cache-Datei, s. u.
    added_at      TEXT DEFAULT (datetime('now')),
    updated_at    TEXT
);

-- Volltextsuche (A1), per Trigger synchron gehalten
CREATE VIRTUAL TABLE books_fts USING fts5(
    title, authors, series, publisher, description, tags,
    content='books', content_rowid='id'
);

CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT);

-- Benannte Sammlungen: many-to-many zu Büchern, unabhängig von Tags/Serie
CREATE TABLE collections (
    id         INTEGER PRIMARY KEY,
    name       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE TABLE book_collections (
    book_id       INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    collection_id INTEGER NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
    added_at      TEXT DEFAULT (datetime('now')),
    PRIMARY KEY (book_id, collection_id)
);
```

- **Cover:** beim Import aus dem EPUB extrahieren (EPUB3: Manifest-Item mit `properties="cover-image"`; EPUB2: `<meta name="cover">` → Manifest-ID) und als `covers/<id>.jpg` cachen – nicht als BLOB in der DB (hält DB klein, UI lädt schnell).
- **Migration:** bestehende `metadata.json` + vorhandene Archivdateien per Skript in die DB übernehmen; `file_hash` erkennt Duplikate.
- **Ablageort:** DB, Cover-Cache und Archiv **außerhalb** der Exe, z. B. `~/.epuby/` bzw. `%APPDATA%/epuby` (portabel: Ordner neben der Exe, per Einstellung umschaltbar).

### Geprüfte Alternativen

| DB | Bewertung |
|---|---|
| **TinyDB** (JSON-Dokumente) | reizvoll einfach, aber kein FTS, langsame Suche bei vielen Büchern, keine echten Transaktionen → nur für Mini-Sammlungen |
| **DuckDB** | stark analytisch, für CRUD-UI overkill, größeres Packaging |
| **PostgreSQL/MySQL** | Server nötig – widerspricht Single-Exe-Ziel |
| **JSON-Datei pur** (wie bisher) | kein Index, Race Conditions, Suche = alles laden → als alleinige Basis ungeeignet; bleibt als Export-Format sinnvoll |

---

## 4. Architektur

Aktuelle Architekturübersicht mit Mermaid-Diagrammen (Schichten, Importgraph,
Startsequenz, Datenmodell, Datenfluss, Backup, CI/Release): [`ARCHITEKTUR.md`](ARCHITEKTUR.md).

Schichtung, damit UI-Framework austauschbar bleibt (Kernlogik framework-unabhängig):

```
epuby/
├── epuby/
│   ├── core/
│   │   ├── epub.py          # Metadaten lesen/schreiben, Cover extrahieren
│   │   ├── library.py       # Import, Scannen, Duplikate (SHA-256), Export/Kopieren
│   │   └── naming.py        # Namensschema "Titel - Autor", sanitize, Templates
│   ├── db/
│   │   ├── schema.sql
│   │   └── repository.py    # sqlite3: CRUD, FTS-Suche, Filter-Queries
│   └── ui/                  # Flet (bzw. NiceGUI/Qt als Alternative)
│       ├── app.py           # Fenster, Theme (dark/light), Navigation
│       ├── views/           # Bibliothek (Grid), Detail/Edit, Import, Export
│       └── components/      # CoverCard, FilterBar, TagChips, SearchField
├── tests/
└── build/                   # flet build / PyInstaller-Spec
```

### Feature-Umsetzung

- **A1 Suchen:** Suchfeld → FTS5-Match (`books_fts MATCH ?`), Präfix-Suche (`wort*`), Ergebnisse live.
- **A2 Filtern:** Filterleiste mit Chips/Dropdowns (Autor, Serie, Sprache, Jahr, Tags) → SQL `WHERE` kombiniert mit FTS; Facetten-Zähler aus DB.
- **A3 Metadaten editieren:** Detailansicht mit Formular → DB-Update.
  - *Stufe 1:* Änderung nur in der DB (Datei bleibt unangetastet – sicher, schnell).
  - *Stufe 2 (optional):* „In EPUB zurückschreiben“ – OPF im ZIP ersetzen (Standardbibliothek, ZIP neu schreiben). Achtung: ändert Datei-Hash; bewusst als separate Aktion mit Vorschau.
- **A4 Export:** Mehrfachauswahl → Zielordner-Dialog → Kopieren mit wählbarem Namensschema (`{title} - {author}`, `{author}/{title}`, Serien-Ordner …), Kollisionsbehandlung wie im Import-Skript, Fortschrittsanzeige.
- **A5 Design:** Dark Theme default + Toggle (in `settings` persistiert), Cover-Grid mit Hover-Details, Akzentfarbe wählbar.
- **A7 Import:** Button/ Drag & Drop → `Library.import_books` (kopieren, umbenennen, Hash, Cover, DB-Insert); `import/`-Ordner optional weiter beobachtbar.

---

## 5. Bündelung in eine ausführbare Datei – Prüfung

**Ja, möglich – mit allen drei Favoriten.** Details:

| Weg | Passt zu | Ergebnis | Anmerkungen |
|---|---|---|---|
| **`flet build windows/linux`** | Flet | ein Binary (Win/Linux), `.app` (macOS) | Bettet Python + Flutter-Engine ein; erstes Build lädt Flutter-SDK; Icons/Name per CLI-Flags |
| **PyInstaller** (`--onefile --windowed`) | NiceGUI, PySide6, CustomTkinter | eine Exe | NiceGUI: static assets via `--add-data` (offiziell dokumentiert); Qt: Hooks inklusive |
| **Nuitka** | alle | kompilierte Exe/Ordner | schnellerer Start, längerer Build; gute Alternative zu PyInstaller |
| **Briefcase (BeeWare)** | PySide6 u. a. | native Installer (.msi/.dmg/.deb) | wenn Installer statt Einzel-Exe gewünscht |

### Wichtige Caveats (gelten framework-übergreifend)

1. **onefile vs. onedir:** onefile entpackt bei jedem Start ins Temp-Verzeichnis → langsamerer Start, größere AV-False-Positive-Rate. Praxis-Tipp: **onedir bauen und als ZIP verteilen** (oder onefile, wenn „eine Datei“ hartes Kriterium ist).
2. **Daten nie ins Bundle:** DB/Archiv/Cover liegen im Nutzerordner (s. o.), sonst gehen Daten beim Update verloren.
3. **Plattform-Abhängigkeiten:** NiceGUI/pywebview braucht WebView2 (Windows) bzw. webkit2gtk (Linux) auf dem Zielrechner; Flet und PySide6 bringen alles mit.
4. **Build pro Zielplattform:** Windows-Exe muss auf Windows gebaut werden, Linux-Binary auf Linux (CI, z. B. GitHub Actions, löst das).
5. **Antivirus/SmartScreen:** unsignierte Exe → Warnungen; Code-Signing (Windows) bzw. Notarisierung (macOS) kostet Geld, ist für Privatgebrauch aber verzichtbar.
6. **Größe:** realistisch 40–150 MB je nach Framework – für eine Desktop-App unkritisch.

---

## 6. Empfohlener Stack (Kurzfassung)

> **Flet 1.0 (Dark Material 3) + SQLite/FTS5 + `flet build` als Single-Binary**,
> Kernlogik framework-unabhängig in `epuby/core` + `epuby/db`, Daten in `~/.epuby/`.

Begründung: erfüllt A1–A7 mit dem geringsten Aufwand für ein modernes Dark-UI und ein echtes Einzel-Binary ohne Zielrechner-Abhängigkeiten; SQLite ist der Standard für lokale Bibliotheken (Calibre nutzt es ebenfalls).

## 7. Roadmap

| Phase | Inhalt | Ergebnis |
|---|---|---|
| **M1 – Kern** | `epub.py` aus dem Import-Skript herauslösen, Schema + Repository, JSON/Bestands-Migration, Cover-Extraktion | DB befüllt, Tests grün |
| **M2 – UI-Basis** | Flet-App: Dark Theme, Bibliotheks-Grid, Suche (FTS), Filterleiste | Durchsuchbare Sammlung |
| **M3 – Edit & Export** | Detailansicht + Edit-Formular, Tags/Rating, Mehrfachauswahl + Export-Dialog | A3, A4 fertig |
| **M4 – Import & Feinschliff** | Import-UI (Dialog/Drag&Drop), Duplikat-Warnung, Einstellungen (Pfade, Theme, Namensschema) | A7, Politur |
| **M5 – Packaging** | `flet build` für Linux/Windows, Icon, Datenordner-Logik, Smoke-Test auf jungfräulichem System | eine ausführbare Datei |
| **Optional** | Metadaten ins EPUB zurückschreiben, Serien-Ansicht, Statistiken, LAN-Zugriff (dann eher NiceGUI) | Ausbaustufen |

## 8. Risiken & Gegenmaßnahmen

- **Flet 1.0 noch jung** → Kernlogik strikt vom UI trennen; Wechsel zu NiceGUI/PySide6 bleibt dann bezahlbar (nur `ui/` tauschen).
- **Große Bibliothek / UI-Performance** → Pagination/Lazy Loading, Cover-Cache in passender Auflösung, FTS statt LIKE.
- **Metadaten-Qualität** (die Archiv-Dateinamen zeigen: Titel teils abgeschnitten, Autorenformate uneinheitlich) → Edit-UI + optionale Normalisierung („Nachname, Vorname“), Dublettenprüfung über Hash + ISBN.
- **Dateioperationen** → Export immer kopieren statt verschieben; Löschen nur mit Papierkorb/Bestätigung; DB-Transaktionen; abgeleitete Cover und Reader-Caches werden beim Löschen/Sync mitgepflegt, der Papierkorb nur in der Wartung nach zusätzlicher Bestätigung geleert, nie automatisch beim Start.

---

## 9. Umsetzungsstand

| Meilenstein | Status | Details |
|---|---|---|
| Prototyp (Flet, Dark Mode) | ✅ fertig | `prototype.py`: Cover-Grid/Listen, Suche, Filter, Detail-Dialog, Export, Light/Dark-Toggle |
| **M1 – Kern + SQLite** | ✅ fertig | Package `epuby/` (core: epub/naming/library, db: schema/repository), FTS5-Suche, Cover-Cache `data/covers/`, DB `data/library.db`; Archiv migriert (23 Bücher, 23 Cover); Prototyp an DB angebunden – Edits (Titel, Autoren, Serie, Tags) werden dauerhaft gespeichert, **nicht** ins EPUB zurückgeschrieben (Entscheidung 11.12.2026) |
| M2 – UI-Basis | ✅ vorgezogen | Suche/Filter laufen bereits über FTS5 + SQL; Autor-/Sprachfilter mit Facetten-Zählern (12.12.2026) |
| M3 – Edit & Export | ✅ fertig | Edit + Einzel-Export + Löschen (Rückfrage, Papierkorb `.trash/`), Mehrfachauswahl, Massen-Export, Gruppen-Edit, Kontextmenü + Internet-Suche, Export-Vermerk (12.12.2026); Autor:innen-Verwaltung: Umbenennungsdialog + Gruppen-Edit um Autor:innen (18.12.2026, Change `add-author-management`) |
| M4 – Import & Feinschliff | teilweise | Pfad-Einstellungen ✅ (config.toml), Import-UI + SHA-256-Dublettenprüfung ✅ (12.12.2026); Sprachcode-Gruppierung in der App ✅ 16.12.2026 (Change `add-language-grouping`, ohne Import-Eingriff/Migration), weitere Politur offen |
| M5 – Packaging | ✅ erledigt 13.12.2026 | PyInstaller via `scripts/build_desktop.py`; Release-Pipeline baut Linux/Windows-Binaries – seit 15.12.2026 versioniert per Tag (Todo 27) |

**Struktur:** `epuby/core/` (epub, naming, library, authors, reader, config, backup, version, runtime, languages, storage, maintenance, window), `epuby/db/` (schema.sql, repository), `epuby/ui/` (app.py, context.py, selection.py, shortcuts.py, theme.py; views/: library, detail, reader; components/: about, author_rename, books, collections, context_menu, maintenance, modifiers, shortcuts, splash). `epuby.py` ist der Repo-Starter (der frühere `prototype.py`-Shim ist entfernt). Start über `epuby`, `python epuby.py` oder `python -m epuby`. Tests: `tests/` (383 Tests: test_epuby.py, test_authors.py, test_about.py, test_backup.py, test_config.py, test_languages.py, test_maintenance.py, test_pagination.py, test_runtime.py, test_selection.py, test_shortcuts.py, test_storage.py, test_window_state.py, test_ui_smoke.py; `.venv/bin/python -m unittest discover -s tests`). README.md vorhanden (Was/Wie/Bauen, manuelle GUI-Checkliste).

**Phase A – Fundament ✅ (12.12.2026, Todos 1–4):** `pyproject.toml` mit gepinnten Deps (flet[all]==1.1.4, markdownify, beautifulsoup4, tomli-Fallback) und Entry-Point `epuby`; ruff (Lint + Format) als dev-Extra; Logging statt print im Core, Type-Hints; UI modularisiert nach `epuby/ui/`; Konfigdatei mit Pfad-Defaults + Migration.

**Phase B – Quick Wins & UX ✅ (12.12.2026, Todos 5–9):** README.md; Raster-Layout repariert (Cover `expand` statt fixer Höhe → kein Textüberlauf bei schmalen Spalten) und luftiger; Listen-Cover 56×84; Detailansicht mit Button-Leiste unten – Löschen mit Rückfrage, EPUB wandert in `archive/.trash/` (Papierkorb, vom Sync ignoriert, wiederherstellbar), DB-Eintrag wird entfernt (`Library.delete`); Splashscreen mit großem Jahreszeiten-Bild aus `resources/` und knackigem Saison-Slogan (Overlay, 2 s oder Klick); Sommer-Bild dient als Anwendungs-Icon (`resources/icon.png`/`icon.ico`, Fenster-Icon zur Laufzeit, Build-Icon via `flet pack --icon`) – Feinschliff 14.12.2026. **Layout-Feinschliff nach Nutzerfeedback (12.12.):** Cover zentriert (Ursache: Column-Default `START` → `STRETCH` + `Alignment.CENTER`), Kacheln 230 px / Abstand 22 / Padding 20, Liste luftiger (spacing 6, content_padding); Detailansicht 920 px, Metadaten-Höhe dynamisch (Fensterhöhe − 230, 360–640 px → Scrollleiste erst bei Bedarf), Buttons als explizite Reihe am Content-Ende (kein Overflow-Umbruch der actions).

**Phase C – Workflows ✅ (12.12.2026, Todos 10–13, Change `add-selection-workflows`):** Auswahl-Modus mit Checkboxen und Auswahl-Leiste (Anzahl, Exportieren, Bearbeiten, Löschen, Alle sichtbaren, Aufheben); Auswahl als ID-Menge bleibt über Suche/Filter/Ansichtswechsel erhalten und wird bei Refresh gepruned. Massen-Export über Ordner-Dialog (`copy_books` im Worker-Thread, Kollisionsnummerierung, Teilausfall pro Buch, Zeitstempel im UI-Thread), Gruppen-Edit für Serie/Tags (nur ausgefüllte Felder, Tags ersetzen, FTS sofort wirksam), Mehrfach-Löschen mit gemeinsamer Rückfrage → `.trash/`. Rechtsklick-Menü (`ft.ContextMenu`) mit Exportieren, Löschen, Serie/Tags bearbeiten und Google-Suche nach Titel/Autor; gehört das Buch zur Auswahl, wirken die Aktionen auf die Auswahl. „Zuletzt exportiert“ als `last_exported_at` in der DB (idempotente Migration) mit Anzeige in der Detailansicht. 66 Tests grün.

**Filter-Zähler ✅ (12.12.2026, Todo 16, Change `add-filter-counts`):** Autor- und Sprachfilter zeigen „Wert (n)“, „Alle (n)“ die Gesamtzahl im Scope. Die Zähler berücksichtigen Suche und den jeweils anderen Filter (Facetten-Semantik), nutzen denselben WHERE-Aufbau wie die Liste (inkl. LIKE-Fallback bei exotischer FTS-Eingabe) und zählen Mehrfachautoren per `COUNT(DISTINCT id)` einmal. Ein gewählter Wert bleibt bei 0 Treffern als „Wert (0)“ erhalten. 74 Tests grün.

**Import-UI ✅ (12.12.2026, Todo 14, Change `add-import-ui`):** „Importieren …“ in der AppBar öffnet den Verzeichnis-Dialog (Start `~/epuby/import`, sonst Home). `Library.import_books` liest die EPUBs der obersten Ebene, prüft SHA-256 gegen Bestand (`Repository.file_hashes`) und den laufenden Batch, kopiert mit `build_filename`/Kollisionsnummerierung und lässt die Quelle unverändert; Datei-I/O läuft im Worker-Thread, danach `sync()` im UI-Thread. Der Snack meldet „N importiert, M Dubletten übersprungen, K fehlgeschlagen“; Filter und Liste werden aktualisiert. 87 Tests grün.

**CI-Härtung (15.12.2026, Todo 26, Change `add-ci-hardening`):** Eigenständiger Workflow `.github/workflows/ci.yml` prüft bei Push auf `main` und bei Pull Requests Lint (`ruff check .`), Format (`ruff format --check .`) und alle Unit-Tests – auf ubuntu-22.04 und windows-latest (Python 3.12, pip-Cache, `contents: read`, Concurrency-Gruppe gegen Doppel-Läufe, `fail-fast: false`). Kein Build und kein Release aus der CI heraus; `release.yml` blieb in diesem Change unverändert – Todo 27 hat die Release-Trigger auf Tags umverdrahtet (`main` löst nur noch CI aus). README: neuer Abschnitt „Build-&-Release-Checkliste“ für alles headless Nicht-Prüfbare (Binary-Start auf jungfräulichem System, Pfade mit Umlauten/Leerzeichen, Konfig-Pfade inkl. portabel/`EPUBY_CONFIG`, Import-/Export-Dialoge, externes Öffnen, Vollbild/Zen, lange Dateinamen). Der bekannte Mint/EGL-Befund (gebündelte `libstdc++`) war bereits am 14.12. per `epuby/core/runtime.py` behoben (Commit `202b463`, `tests/test_runtime.py`). CI-Läufe auf GitHub sind grün (beide Plattformen); das Linux-Binary v0.1.0 wurde am 16.12.2026 gegen die Checkliste geprüft (Start, Umlaut-/Leerzeichen-Pfade, `EPUBY_CONFIG`, Import/Export, externes Öffnen, Zen, lange Dateinamen) – keine Befunde. Offen ist nur der manuelle Start des Windows-Builds (CI-Build/Tests grün); Change implementiert, validiert und archiviert.

**OpenSpec integriert ✅ (12.12.2026, Todo 2):** CLI 2.4.0, Init mit OpenCode-Integration (Skills in `.agents/skills/`, Projektscope), Telemetrie deaktiviert. `openspec/config.yaml` enthält Projektkontext (harte Entscheidungen, Tests/ruff, Deutsch) und Artefakt-Regeln. Baseline: 16 valide Specs unter `openspec/specs/` (author-management, ci, collections, config, delete-trash, export, import, keyboard-shortcuts, library-sync, maintenance, metadata-edit, reader, release, search-filter, ui-library, window-state). Changes `add-selection-workflows` (10–13), `add-filter-counts` (16), `add-import-ui` (14), `improve-reader-comfort` (17/17b), `add-reader-zen` (18a), `add-language-grouping` (15), `add-tag-releases` (27), `add-ci-hardening` (26), `add-about-dialog` (22), `add-keyboard-shortcuts` (28), `add-author-management` (29+30), `fix-ui-feedback` (33–36), `rework-multi-selection` (37), `add-collections` (31), `refine-collections-and-performance`, `reader-pagination` (32) und `add-library-maintenance` (25) sind implementiert, validiert und archiviert; ihre Deltas sind in die Baseline gemergt. KONZEPT.md bleibt Entscheidungs-/Historien-Dokument, OpenSpec übernimmt den Spec-Workflow für neue Features.

**Release über Tags (15.12.2026, Todo 27, Change `add-tag-releases`):** `release.yml` triggert nur noch auf Tags `v*` (main-Push und `workflow_dispatch` entfallen; `main` löst nur CI aus). Ein eigener `check`-Job validiert das Tag-Format (`vX.Y.Z`) und vergleicht es mit `pyproject.version` – bei Abweichung Abbruch vor dem Build. Die Assets tragen den Tag (`epuby-vX.Y.Z-linux-x86_64`, `…-windows-x86_64.exe`); das Release „epuby vX.Y.Z“ enthält Tag-Info (Version, Tag, Commit, Run-Link, Plattform-Hinweise) und einen generierten Changelog (`--generate-notes --latest`). Kein bewegliches „latest“-Release mehr; das alte wird einmalig entfernt. README: „Aktuelle Version: vX.Y.Z“, versioniertes Namensschema und Version-Bump-Prozess (pyproject → README → Commit → Tag → Push). Release **v0.1.0 am 15.12.2026 veröffentlicht** (4/4 Jobs grün, versionierte Assets, Tag-Info + Changelog, `/releases/latest` → v0.1.0); das alte „latest“-Release und der Tag `latest` wurden am 16.12.2026 entfernt. Change implementiert, validiert und archiviert.

**Sprachcode-Gruppierung (16.12.2026, Todo 15, Change `add-language-grouping`):** Die App fasst Sprachvarianten ausschließlich für Anzeige und Filter zusammen – Import und DB bleiben unverändert. `epuby/core/languages.py` bildet den Primärtag auf einen kanonischen Code ab (trimmen, Subtag nach `-`/`_`/`/`, ISO 639-2/B und /T auf 639-1: `de`, `de-DE`, `de_DE`, `deu`, `ger` → `DE`, `en-US`/`eng` → `EN`; unbekannt `xyz` → `XYZ`, leer bleibt leer). Das Repository registriert `language_code` als deterministische SQL-Funktion; `language_counts`, `list_books` und `count_matching` gruppieren bzw. filtern darauf, der Filterwert wird ebenfalls normalisiert. Das Sprach-Dropdown zeigt `DE (n)` und filtert alle Rohvarianten; Karten und Detailansicht bleiben roh. Keine Migration; Change implementiert, validiert und archiviert.

**About-Dialog & Versionsanzeige (16.12.2026, Todo 22, Change `add-about-dialog`):** Ein Info-Button (`Icons.INFO_OUTLINE`) in der AppBar öffnet „Über epuby“. `epuby/ui/components/about.py` liefert die Einträge (App-Version aus `importlib.metadata`, Fallback `0.1.0`; Flet- und Python-Version; DB- und Archiv-Pfad; Lizenz Apache 2.0) sowie den Dialog mit GitHub-Link (öffnet den Standardbrowser) und Danke-Text; „Schließen“ schließt ihn. Das bisherige AppBar-Badge „M1 · SQLite“ zeigt jetzt `v0.1.0` (dieselbe Versionsquelle). Headless getestet: Einträge, Fallback ohne Metadaten, Link und Dialog-Aufbau über Stub-Page. 151 Tests grün; Change implementiert, validiert und archiviert.

**Tastenkürzel (17.12.2026, Todo 28, Change `add-keyboard-shortcuts`):** `epuby/ui/shortcuts.py` kapselt Normalisierung/Aliase, exaktes Modifier-Matching (inkl. `Plus`/`Minus`-Layouttoleranz), `event_combo`, den Dialog-Guard (`active_dialog`/`is_dialog_open`: nur offene `ft.AlertDialog`, Snackbars ignorieren) und die Keymaps `LIBRARY_SHORTCUTS`, `DETAIL_SHORTCUTS`, `READER_SHORTCUTS`. Bibliothek/Verwaltung: `Strg+F` Suche fokussieren (Fokus-Tracking, `focus()` via `page.run_task`), `Strg+I` Import, `Strg+Shift+A` Auswahl-Modus, `Strg+A` alle sichtbaren auswählen, `Esc` Auswahl/Modus verlassen, `Strg+E` Auswahl exportieren, `Entf`/`Backspace` Auswahl löschen (Rückfrage), `Enter` Detail bei genau einem Buch, `Strg+Shift+L` Raster/Liste. Detail-Dialog: eigener Handler nur bei oberstem Dialog, `Strg+S` speichert wie der Button; vorheriger Handler wird bei Speichern/Zurück/Lesen/Löschen/`on_dismiss` wiederhergestellt. Reader: `Alt+Links/Rechts` Kapitel, `F11`/`Esc` Zen, `Strg+Plus/Minus` Schrift, `Strg+Links/Rechts` Lesebreite (20-px-Schritte, 480–900), `Strg+1/2/3` Hell/Sepia/Dunkel, `Alt+Hoch/Runter` Temperatur (0,1, −1…+1), Werte persistiert; natives Scrollen bleibt unangetastet. `F1` öffnet in Bibliothek und Reader den Dialog „Tastenkürzel“ (`epuby/ui/components/shortcuts.py`), ebenso der AppBar-Tastatur-Button; Tooltips nennen die Kürzel. Guards: offene Dialoge blockieren, Suchfokus schützt die Texteingabe (außer `Strg+F`/`F1`), fehlende Vorbedingungen sind No-ops. 184 Tests grün (u. a. `tests/test_shortcuts.py`); Change implementiert, validiert und archiviert.

**Datenablage (konfigurierbar, Todo 4):** `epuby/core/config.py` liest in Reihenfolge `EPUBY_CONFIG` (Env) → `<Projekt>/epuby.toml` (portabel) → `~/epuby/config.toml` (Default; wird bei Erststart kommentiert erzeugt). Defaults: DB/Cover/Reader-Cache in `~/epuby/db`, Archiv in `~/epuby/archive`, Export-Default `~/epuby/export` (Startordner des Export-Dialogs). Beim Erststart werden alte Projektdaten (`data/`, `archive/`) einmalig und idempotent an die konfigurierten Pfade migriert – nur wenn das Ziel noch keinen eigenen Bestand hat; beide Bestände werden bewusst nicht gemischt (Warnung im Log). Archiv bleibt Quelle der Wahrheit für Dateien. Sync beim App-Start prüft Größe/mtime + SHA-256; manuelle Felder (Serie, Tags, Rating) bleiben bei Datei-Updates erhalten.

**Autor:innen-Verwaltung (18.12.2026, Todos 29+30, Change `add-author-management`):** `epuby/core/authors.py` bündelt die framework-freie Logik: `parse_authors`/`format_authors` (Semikolon trennt, Komma bleibt im Namen), Signatur/Variantenerkennung (Komma-Form, Groß-/Kleinschreibung, Satzzeichen/Akzente), Umwandlung zwischen „Vorname Nachname“ und „Nachname, Vorname“ (Einzelwort/mehrere Kommas ohne eindeutige Form), Vorschlagsliste, Dubletten-/Listenhelfer und `author_sort`-Pflege. Der Toolbar-Dialog „Autor:innen-Namen vereinheitlichen“ (`epuby/ui/components/author_rename.py`) bietet Quell-/Zielauswahl, Vorschau der exakten Treffer und Bestätigung („nur Datenbank, EPUBs bleiben unverändert“); `Repository.rename_author` benennt atomar in einer Transaktion um (Dublettenvermeidung, `author_sort`, FTS per Trigger, Rollback bei Fehler), der aktive Autorfilter folgt dem neuen Namen. Der Gruppen-Dialog und das Kontextmenü heißen „Metadaten bearbeiten“: Autor:innen werden per Semikolon eingegeben, standardmäßig ohne Dubletten hinzugefügt, Ersetzen nur per Checkbox mit roter Warnung und zusätzlicher Rückfrage; leere Eingaben ändern nichts, `save_edits_many` zählt tatsächlich geänderte Bücher und pflegt `author_sort`. 225 Tests grün (u. a. `tests/test_authors.py`); Change implementiert, validiert und archiviert.

**Phase H – Mehrfachauswahl überarbeitet (21.12.2026, Todo 37, Change `rework-multi-selection`):** Auswahl-Modus, Checkboxen, AppBar-Umschalter und `Strg+Shift+A` entfallen; `Strg+A` wählt direkt alle sichtbaren Bücher, `Esc` leert die Auswahl. Ausgewählte Kacheln/Zeilen zeigen nur eine Umrandung (`Card.shape`/`ListTile.shape` als `RoundedRectangleBorder` mit Radius 12, 2 px in Seed-Farbe; sonst transparent/0) – gleiche Geometrie, kein Layoutsprung. Framework-freie Logik in `epuby/ui/selection.py` (`ModifierState`, `SelectionState`, `DoubleClickTracker`, `resolve_primary`): Einfachklick ersetzt die Auswahl durch das Buch und setzt den Anker; `Strg+Klick` toggelt und setzt den Anker; `Shift+Klick` wählt den Bereich Anker…Buch in der aktuell sichtbaren Reihenfolge (fehlt der Anker, nur das geklickte Buch); Rechtsklick bleibt auswahlneutral. Doppelklick öffnet den Detail-Editor über eine eigene 400-ms-Zeitmessung (`time.monotonic`, injizierbare Uhr) statt `GestureDetector.on_double_tap`: Der erste Klick wirkt sofort, der zweite Klick auf dasselbe Buch im Fenster öffnet ohne erneute Auswahländerung; Modifier-Klicks gelten nie als Doppelklick, schnelle Klicks auf verschiedene Bücher bleiben Einzelklicks. Die Filter-Toolbar bleibt immer sichtbar; die Auswahl-Leiste erscheint nur bei nichtleerer Auswahl darunter und verschwindet sonst; Auswahl und Anker überleben Suche/Filter/Ansichtswechsel und werden bei `refresh()`/Löschen gepruned, Änderungen patchen nur betroffene Controls und die Leiste (keine Rebuilds, kein Umsortieren). Flet-1.1.4-Befund: `TapEvent` trägt keine Modifier-Flags, und ein `KeyboardListener` um Inhalte/Reader ist wegen des bekannten Layout-/Transform-Problems unbrauchbar; deshalb mountet `epuby/ui/components/modifiers.py` einen 1×1-`KeyboardListener`-Begleiter (`autofocus`, Key-Down/Up → `ModifierState`) im Bibliotheks-Stack, synchronisiert Page-Keydown-Flags und setzt bei Suchfokus/Dialog/Reader-/Detailwechsel/Wiederanzeige zurück, Refokus per `page.run_task`. Tooltips, Hilfe-Dialog, README und GUI-Prüfpunkte sind angepasst; 290 Tests grün. **Nachtrag 21.12.2026:** Die Listenansicht wurde samt Ansichts-Umschalter in der AppBar, `book_row`/`ListTile`, `state["grid"]`, `toggle_view` und `Strg+Shift+L` entfernt – die Bibliothek ist ausschließlich das Cover-Raster.

**Rechtsklick & gezielte Auswahl-Updates (19.12.2026, Todo 33, Change `fix-ui-feedback`):** Kacheln/Zeilen liefern `BookItem`-Handles (Control, Checkbox, Primäraktion); der Kontextmenü-Wrapper trennt Primär- und Sekundärtap, öffnet das `ft.ContextMenu` nur beim Rechtsklick an der Zeigerposition und deaktiviert den automatischen Trigger. Menüaktionen lösen ihren Scope (Buch ∈ Auswahl → gesamte Auswahl, sonst Einzelbuch) erst beim Klick gegen den aktuellen Auswahlstand auf; „Metadaten bearbeiten …“ öffnet entsprechend Gruppen-Dialog oder Detailansicht. `_toggle_selection`, `select_all_visible` und `clear_selection` aktualisieren nur betroffene Checkboxen und die Auswahl-Leiste, statt die Ansicht neu zu bauen; `refresh()` pflegt die Handle-Map und bereinigt gelöschte IDs. Nachschärfung 19.12.2026: Checkboxen liegen dauerhaft (im Normalmodus ausgeblendet) in Kacheln/Zeilen, der Moduswechsel aktualisiert nur Checkbox-Sichtbarkeit und Leiste ohne `refresh()`, und „Alle sichtbaren“/„Aufheben“ patchen die sichtbare Ansicht sowie die Auswahl-Leiste als jeweils einen Block; direkte Checkbox-Events überspringen redundante Einzel-Patches.

**Sammlungen (21.12.2026, Todo 31, Change `add-collections`):** Benannte Sammlungen sind reine DB-Daten mit Many-to-Many-Zuordnung zu Büchern – unabhängig von Tags und Serie, ohne Änderung an EPUB-Dateien oder am Backup-Format. `epuby/db/schema.sql` ergänzt `collections` (Name getrimmt, nicht leer, Unicode-casefold eindeutig, `NOCASE` als DB-Absicherung) und `book_collections` (zusammengesetzter Primärschlüssel gegen Dubletten, Fremdschlüssel mit `ON DELETE CASCADE` auf Buch und Sammlung, Index auf `collection_id`); bestehende DBs und alte Sicherungen erhalten die Tabellen idempotent beim nächsten Start. `Repository` bietet CRUD (`create_collection`, `rename_collection`, `delete_collection`, `list_collections`), Zuordnung (`add_books_to_collection`, `remove_books_from_collection`, `collection_book_ids`, `collections_for_book`) sowie kombinierte Filter/Zähler (`collection_id` optional in `_where`/`_query_filtered`/`list_books`/`count_matching`/`author_counts`/`language_counts`, `collection_counts`). Sammlungszähler ignorieren den Sammlungsfilter selbst; Autoren-/Sprachzähler berücksichtigen ihn zusätzlich. Die UI (`epuby/ui/components/collections.py`) bietet den Rechtsklick-Eintrag „Zu Sammlung hinzufügen …“ für Einzelbuch oder Auswahl mit Status „alle/teilweise/nicht zugeordnet“ und Hinzufügen/Entfernen, den Toolbar-Dialog „Sammlungen verwalten …“ (Anlegen, Umbenennen, Löschen mit Bestätigung), das Toolbar-Dropdown „Sammlung“ („Alle (n)“/„Name (n)“, 0-Treffer-Erhalt) und die schreibgeschützte Detailzeile „Sammlungen“. Löschen eines Buchs oder einer Sammlung entfernt nur Zuordnungen; Backups sichern die Tabellen automatisch mit, alte Backups starten sauber. Tests in `tests/test_epuby.py`, `tests/test_ui_smoke.py`, `tests/test_backup.py`. **Nachtrag 22.12.2026 (Change `refine-collections-and-performance`):** Der Zuordnungsdialog enthält „Neue Sammlung“ + „Anlegen & hinzufügen“; neue Sammlungen folgen denselben Namensregeln, ordnen die Zielbücher sofort zu, zeigen Validierungsfehler inline und aktualisieren Liste sowie Toolbar-Zähler ohne erneutes Öffnen. Für große Bestände hält `LibraryView` einen Kachel-/Menü-Cache mit Metadaten-Signatur (unveränderte Kacheln werden wiederverwendet, nur neue/geänderte neu gebaut, Löschen/Restore bereinigen den Cache), bündelt Mehrfach-Auswahlupdates zu einem Raster-Patch und prunt über `Repository.existing_book_ids` nur noch ausgewählte/verankerte IDs statt des gesamten Bestands. Messung mit 956 Büchern: Filter-/Suchwechsel ~0,5–44 ms statt ~0,85–0,9 s für einen vollständigen Neuaufbau; „Alle sichtbaren“/„Aufheben“ ~8 ms.

**Auswahl bei Filter-/Suchwechsel (23.12.2026, todo_2):** Ändern Suche oder ein Filter (Sammlung, Autor:in, Sprache) die Anzahl der angezeigten Bücher, verwirft `LibraryView.refresh(reset_selection_on_count_change=True)` Auswahl und Anker vor dem Neuaufbau; Sortierwechsel und Refresh ohne geänderte Trefferzahl erhalten die Auswahl. `LibraryView._set_filter` setzt das für alle Filter außer Sortierung, `_on_search` nach dem Debounce; das Suchfeld bleibt unverändert. README, OpenSpec-Spec `ui-library` und Smoke-Tests angepasst.

**Datenleichen & Wartung (25.12.2026, Todo 25, Change `add-library-maintenance`):** Prävention und sicherer Altbestands-Abbau sind getrennt: `Library.delete()` entfernt nach dem Verschieben in `.trash/` den Reader-Cache und ein nicht mehr referenziertes Cover; `Library.sync()` räumt bei ersetzten/entfernten Büchern deren alten Reader-Cache und nicht mehr referenziertes Cover auf und erzeugt bei unveränderten Büchern ein fehlendes Cover neu. Gemeinsame Cache-Schlüssel-, Cover-Pfad- und Namenshelfer liegen framework-frei in `epuby/core/storage.py`. Der Wartungskern `epuby/core/maintenance.py` bietet einen reinen, schreibfreien Scan (`scan_maintenance(archive_dir, data_dir, books)` mit DB-Momentaufnahme) für verwaiste Cover, veraltete Reader-Caches, fehlende Cover, Papierkorb-Dateien sowie DB-/Archiv-Drift (fehlende Archivdateien, unindizierte und nicht indexierbare EPUBs) samt Größen und einen geordneten Lauf (`run_maintenance` mit frischer Worker-Verbindung, Fehlertoleranz je Eintrag, Idempotenz): optional defekte EPUBs kollisionssicher in `.trash/` verschieben (nie direkt löschen, DB-Eintrag über die Lösch-Semantik entfernen), Sync, fehlende Cover neu erzeugen, verwaiste Cover und veraltete Reader-Caches entfernen, zuletzt optional den Papierkorb leeren (`.trash/` bleibt; `freed_bytes` zählt nur gelöschte Bytes). Der Dialog „Wartung …“ in der AppBar (`epuby/ui/components/maintenance.py`) zeigt zuerst eine read-only-Vorschau mit Checkboxen, Anzahl/Größe und Details; Standard sind Cover-/Cache-Bereinigung, Cover-Reparatur und Abgleich, Papierkorb-Leerung und defekte EPUBs sind aus und verlangen eine zusätzliche Bestätigung mit roter Warnung. Scan und Lauf laufen per `asyncio.to_thread`, während des Laufs sperren `esc=False` und ein lokales Flag den Dialog; ein leichtes Betriebs-Flag in `AppContext` verhindert parallele Datenoperationen mit Import, Sicherung/Wiederherstellung und Wartung. Sicherheitsregeln: nur in konfigurierten Ordnern, keine Symlink-Verfolgung, Papierkorb nie automatisch leeren, kein Start-Cleanup, unverändertes Backup-/Export-Format. Tests in `tests/test_storage.py`, `tests/test_maintenance.py`, `tests/test_epuby.py` und `tests/test_ui_smoke.py`; Change implementiert, validiert und archiviert.

**Datenqualität:** Autorenformate („Fanu, Sheridan le“ vs. „Han Kang“) ✅ 18.12.2026 (Change `add-author-management`): Dialog „Autor:innen-Namen vereinheitlichen“ schlägt Bestandsvarianten und die Umwandlung zwischen „Vorname Nachname“ und „Nachname, Vorname“ vor, zeigt Vorschau und Bestätigung und benennt den exakt gewählten Namen atomar in der DB um (Dublettenvermeidung, `author_sort`, FTS per Trigger, aktiver Autorfilter folgt); bewusst kein Fuzzy-Matching, EPUBs bleiben unverändert. Sprachcodes (`de`, `de-DE`, `deu`, `ger`) werden in der App gruppiert (Entscheidung 16.12., Change `add-language-grouping`), Import und DB bleiben unverändert.

---

## 10. Reader-Machbarkeit (geprüft 12.12.2026)

**Frage:** Können EPUBs in der App zum Lesen angezeigt werden? **Ja – über Markdown-Rendering.**

| Weg | Bewertung |
|---|---|
| **Flet WebView (`flet-webview`)** | ❌_offiziell nur macOS/iOS/Android/Web – **kein Linux/Windows-Desktop** (offenes Issue flet-dev/flet-webview#17; Community-Extension `flet-webview-all` existiert, aber unreif für Packaging) |
| **XHTML → Markdown + `ft.Markdown`** ⭐ | ✅ umgesetzt: EPUB-Spine (Lesereihenfolge) + TOC (EPUB3-Nav/EPUB2-NCX) → Kapitel-Navigation; `markdownify` konvertiert; Bilder als Assets; `MarkdownStyleSheet` für Schriftgröße/Dark Mode; interne TOC-Links springen ins Kapitel |
| **Externer Reader** | ✅ Fallback-Button „Extern öffnen“ (xdg-open/startfile/open) – volles Original-Layout |
| PySide6 + QWebEngineView | Volles HTML/CSS-Rendering, aber Framework-Wechsel – nur falls Reader zum Kernfeature wird |

**Umgesetzt (13.12.2026, Change `improve-reader-comfort`):** `epuby/core/reader.py` (`EpubReader`: Extraktion nach `data/reader/`, Spine, TOC, Markdown-Cache, Bild-Rewrite, `find_chapter`, Frontmatter-Heuristik `first_content_index`). UI: „Lesen“-Button im Detail-Dialog + Buch-Icon in der Listenansicht → eigene Leseansicht statt Dialog mit Kapitel-Dropdown, vor/zurück, Schriftgröße 12–28 px, einstellbarer Lesebreite (480–900 px, Default 720) und Serif-Typografie. Lesefarbschemata Hell/Sepia/Dunkel unabhängig vom App-Theme, Hintergrundtemperatur kalt→warm; Frontmatter wird beim Start übersprungen. Leseposition (Kapitel + Scroll) pro Buch in `reading_positions`, Darstellung in `settings`; „Zurück“ stellt die Bibliothek samt Zustand wieder her. 101 Tests grün, GUI-Smoke durchgeführt.

**Fenstergröße merken (19.12.2026, Todo 36, Change `fix-ui-feedback`):** `epuby/core/window.py` kapselt framework-frei die Schlüssel `window.width`/`window.height` in der `settings`-Tabelle (`DEFAULT_WIDTH=1280`, `DEFAULT_HEIGHT=860`, `MIN_WIDTH=960`, `MIN_HEIGHT=620`), Validierung endlicher positiver Zahlen und Begrenzung auf das Mindestmaß; fehlende/ungültige Werte fallen auf 1280×860 zurück. `epuby/ui/app.py` lädt die gespeicherte Größe nach Öffnen der Bibliothek und vor dem ersten `page.add`/Splash, setzt das Mindestmaß und registriert `page.window.on_event`: Bei `RESIZED`/`CLOSE` werden die aktuellen Maße gespeichert, sofern weder `full_screen` (inkl. Zen) noch `minimized` noch `maximized` aktiv sind; Fehler werden geloggt, `prevent_close` bleibt ungesetzt. Keine Schema- oder Datenmigration (Tests: `tests/test_window_state.py`).

**Dialoge per Esc schließen (19.12.2026, Todo 35, Change `fix-ui-feedback`):** `epuby/ui/shortcuts.py` ergänzt `handle_dialog_escape`, `DIALOG_SHORTCUTS` und den Dialog-Guard: Bei `Esc` wird der über `active_dialog` ermittelte oberste offene `AlertDialog` geschlossen (Snackbars zählen nicht). `dialog.data["esc"]` kann einen eigenen Schließen-Callback tragen – der Detail-Dialog registriert dort sein `close` samt Wiederherstellung des vorherigen Keyboard-Handlers – oder mit `False` `Esc` ausnehmen (Import-Fortschritt). Ohne Eintrag wird `page.pop_dialog()` aufgerufen; verschachtelte Rückfragen schließen nur sich selbst, danach wirkt `Esc` wieder auf Detail/Reader/Bibliothek. App-Bibliotheks-, `LibraryView`-, Detail- und Reader-Handler rufen den Helfer vor ihrem Dialog-Guard auf; die Hilfe zeigt im Abschnitt „Dialoge“ `Esc` mit „Dialog schließen“.

**Zen-Modus (14.12.2026, Change `add-reader-zen`, archiviert 15.12.2026):** In der Reader-Kopfleiste blendet eine Aktion AppBar, Kapitel-/Darstellungsleiste und Trennlinie aus und schaltet ins Vollbild. Ausstieg über `Esc` (Page-Keyboard-Handler für die Lebensdauer der View) oder die schwebende Schaltfläche oben rechts; der vorherige Vollbild- und Leisten-Zustand wird wiederhergestellt. Der Modus ist sitzungsbezogen und wird nicht gespeichert. Ein `ft.KeyboardListener` um die Lesefläche erwies sich in Flet 1.1.4 als unbrauchbar (Layout-/Transform-Fehler, Lesefläche oben links) und wurde ersetzt; die Lesebreite bleibt dabei zentriert. Das Delta (Requirement „Zen-Modus“) ist in die reader-Baseline gemergt. Zen für Bibliothek/Verwaltung wird nicht weiterverfolgt (Entscheidung 18.12.2026).

**Reader-Startfarbschema (19.12.2026, Todo 34, Change `fix-ui-feedback`):** Ohne gültiges gespeichertes `reader.scheme` übernimmt der Reader beim Öffnen das aktuelle App-Theme der Verwaltung (`page.theme_mode == DARK` → Leseschema `dunkel`, sonst `hell`); ein gespeichertes Schema (Hell/Sepia/Dunkel) hat Vorrang. Das Laden speichert die Ableitung nicht, `_set_scheme` bleibt die einzige Persistenz und ändert `page.theme_mode` nicht.

**Seitenblättern (22.12.2026, Todo 32, Change `reader-pagination`):** Die frühere Entscheidung „Paginierung verworfen“ (Todo 17b) wurde revidiert, nachdem die Machbarkeit mit der installierten Flet-Version 1.1.4 geprüft wurde: `OnScrollEvent` liefert `viewport_dimension` und `extent_total`, `ScrollableControl.scroll_to()` verschiebt pixelgenau. Die Lesefläche zeigt genau eine Seite in Höhe des sichtbaren Viewports (`ScrollMode.HIDDEN`); die Seitenanzahl je Kapitel ergibt sich aus der gemessenen Inhaltshöhe (`ceil(extent_total / viewport_dimension)`) und funktioniert damit für Überschriften, Bilder und Tabellen sowie bei Fenster-, Schrift- und Breitenänderungen. Framework-freie Seitenlogik liegt in `epuby/ui/pagination.py`; `Bild auf/ab`, `Leertaste`, `Pfeil hoch/runter`, Seiten-Schaltflächen und schmale Klick-Zonen links/rechts blättern über Kapitelgrenzen hinweg (Mitte frei für Textauswahl und interne Links), die Werkzeugleiste zeigt „Seite n von m“, und im Zen-Modus bleibt das Blättern aktiv. `reading_positions` speichert seither `(chapter, page)`; eine additive, idempotente Migration überführt alte Datensätze mit `scroll_offset` auf Seite 0 des gespeicherten Kapitels (Backup-Format unverändert).

**Grenzen des Markdown-Readers:** Original-CSS/Layout geht verloren (für Romane unkritisch); Tabellen/Fußnoten nur vereinfacht; Buch-Bilder werden als Assets geladen (Darstellung je nach Flet-Markdown-Bildunterstützung). Das Seitenfenster bricht an der sichtbaren Lesefläche um, nicht an EPUB-CSS-Seitenumbrüchen; für Original-Layout und Werktreue: „Extern öffnen“.

**Mögliche Ausbaustufen:** Lesezeichen, Lesefortschritt in Prozent, Zwei-Spalten-Layout, Volltextsuche im Buch.

---

## 11. Backlog – für später vorgemerkt

| Punkt | Notiz | Status |
|---|---|---|
| **Leseansicht optimieren** | ✅ erledigt 13.12.2026 (Change `improve-reader-comfort`, archiviert): eigene Ansicht, einstellbare Lesebreite/Serif, Sepia-Hell-Dunkel + Temperatur, Frontmatter überspringen, Leseposition; Seitenblättern über das gesamte Buch ✅ 22.12.2026 (Todo 32, Change `reader-pagination`) | erledigt |
| Mehrfach-Export (M3 Rest) | Mehrere Bücher auswählen → Zielordner-Dialog, Namensschema | ✅ erledigt 12.12.2026 |
| Import-UI + Normalisierung (M4) | `import/` → `archive/` per Knopfdruck ✅ 12.12.2026 (UI-Dialog + SHA-256-Dubletten); Fortschritt + Ergebnisdialog + CSV-Protokoll ✅ 14.12.2026 (Todos 24); Sprachcodes (`de`/`de-DE`/`deu`/`ger`) in der App gruppiert ✅ 16.12.2026 (Change `add-language-grouping`, Dropdown `DE (n)`); Autorenformate ✅ 18.12.2026 (Change `add-author-management`) | ✅ umgesetzt; weitere Politur offen |
| Packaging (M5) | PyInstaller via `scripts/build_desktop.py` → Linux/Windows-Binary; GitHub-Workflow baut versionierte Tag-Releases (`epuby-vX.Y.Z-…`) mit Tag-Info | ✅ erledigt 13.12.2026; Tag-Releases 15.12.2026 (Todo 27) |
| Autoren-Semantik | Detail-Editor trennt Autor:innen an `;`, Komma bleibt im Namen („Fanu, Sheridan le“); Import unverändert | ✅ erledigt 14.12.2026 (Todos 20) |
| Autor:innen-Verwaltung | Dialog „Autor:innen-Namen vereinheitlichen“ (Varianten/Umwandlung, Vorschau, Bestätigung, atomare DB-Umbenennung) und Gruppen-Edit „Metadaten bearbeiten“ (Autor:innen hinzufügen als Standard, Ersetzen mit Warnung/Rückfrage); `author_sort` und FTS konsistent, EPUBs unverändert | ✅ erledigt 18.12.2026 (Todos 29+30, Change `add-author-management`) |
| Backup & Restore | ZIP mit konsistenter DB (SQLite-Backup-API), Covern, Archiv und Konfig-Referenz; `.trash`/Reader-Cache außen vor; CLI `-backup`/`-restore`; Restore prüft und lädt die Bibliothek neu | ✅ erledigt 14.12.2026 (Todos 23) |
| Metadaten ins EPUB zurückschreiben | Bewusst vertagt (Entscheidung 11.12.2026: erst mal nur DB); optional als separate Aktion mit Vorschau | vertagt |
| Datenleichen & Wartung | Wartungsdialog mit Vorschau, Standardauswahl und Bestätigung; Prävention in Löschen/Sync; `.trash/` nur auf Auswahl leeren, keine Startbereinigung | ✅ erledigt 25.12.2026 (Todo 25, Change `add-library-maintenance`) |