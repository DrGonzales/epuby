# epuby

Eine Desktop-App zur Verwaltung der eigenen EPUB-Sammlung: moderne Dark-Mode-Oberfläche
(Flet), SQLite mit Volltextsuche (FTS5), integrierter Lesemodus. Lokal, single-user,
keine Cloud.

## Screenshots

Die Bilder zeigen eine Demo-Bibliothek (keine echten Sammlungsdaten).

**Bibliothek** – Cover-Raster mit Volltextsuche und Filtern samt Trefferzahlen:

![Bibliothek mit Cover-Raster, Suche und Filtern](screenshots/epuby_verwaltung.jpg)

**Detailansicht** – Metadaten bearbeiten, Datei-Infos, Exportieren und Lesen:

![Detailansicht mit Metadaten-Formular und Datei-Infos](screenshots/epuby_detail.jpg)

**Lesemodus** – einstellbare Lesebreite, Schriftgröße und Leseschema; der Zen-Modus
blendet die Leisten aus und geht ins Vollbild:

![Lesemodus mit Kapitel-Navigation und Darstellungsreglern](screenshots/epuby_reader.jpg)

## Was macht es?

- **Bibliothek:** Scannt den Archiv-Ordner, liest Metadaten und Cover aus jedem EPUB
  und hält alles in einer SQLite-Datenbank (`library.db`) mit Cover-Cache.
- **Suchen & Filtern:** Volltextsuche über Titel, Autor, Verlag, Beschreibung, Tags
  (FTS5, Präfix-Suche); Autor- und Sprachfilter mit Trefferzahlen („Wert (n)“,
  berücksichtigen Suche und den jeweils anderen Filter); Sortierung nach Titel,
  Autor, Jahr.
- **Ansichten:** Cover-Raster und Listenansicht, Light/Dark-Toggle.
- **Mehrfachauswahl:** Auswahl-Modus mit Checkboxen an Kacheln/Zeilen und
  Auswahl-Leiste (Exportieren, Bearbeiten, Löschen); die Auswahl bleibt bei
  Suche, Filter- und Ansichtswechsel erhalten.
- **Metadaten bearbeiten:** Titel, Autor(en), Serie, Tags – gespeichert in der DB;
  die EPUB-Datei bleibt unangetastet (bewusste Entscheidung, siehe `KONZEPT.md`).
  Mehrere Autor:innen werden mit Semikolon getrennt, damit Kommas in Namen
  („Fanu, Sheridan le“) erhalten bleiben.
- **Gruppen-Metadaten:** Serie/Tags für alle ausgewählten Bücher setzen; nur
  ausgefüllte Felder werden angewendet.
- **Export:** Einzelne Bücher per Dialog oder die ganze Auswahl per Ordner-Dialog
  an ein Ziel kopieren (Kollisionsnummerierung, Startordner = konfigurierter
  Export-Pfad); das Original bleibt erhalten. „Zuletzt exportiert“ wird in der
  Detailansicht vermerkt.
- **Kontextmenü:** Rechtsklick auf Kachel/Zeile – Exportieren, Löschen,
  Serie/Tags bearbeiten, Internet-Suche nach Titel oder Autor; bei aktiver
  Auswahl wirken die Aktionen auf die gesamte Auswahl.
- **Lesen:** Eigene Leseansicht mit Kapitel-Navigation (EPUB3-Nav/EPUB2-NCX),
  einstellbarer Lesebreite (480–900 px) und Serif-Typografie, Schriftgröße
  12–28 px, Leseschema Hell/Sepia/Dunkel plus Temperaturregler; Frontmatter wird
  übersprungen, die letzte Leseposition pro Buch gespeichert. **Zen-Modus**
  blendet Leisten aus, geht ins Vollbild und lässt sich über `Esc` oder die
  schwebende Schaltfläche verlassen. „Extern öffnen“ bleibt der Fallback für
  volles Original-Layout.
- **Löschen mit Rückfrage:** Einzelne oder alle ausgewählten Bücher; die EPUBs
  wandern in den Papierkorb (`.trash/` im Archiv) und sind wiederherstellbar.
- **Backup & Restore:** ZIP-Sicherung aus der AppBar oder per
  `epuby -backup DATEI` mit konsistenter Datenbank, Covern, Archiv und
  Konfig-Referenz. Beim Restore wird das Format geprüft, nachgefragt und die
  Bibliothek neu geladen; `.trash/` und der Reader-Cache bleiben außen vor.
- **Import (UI):** „Importieren …“ in der AppBar, Ordner wählen; EPUBs der
  obersten Ebene werden ins Archiv kopiert (Quelle bleibt unverändert),
  inhaltlich identische Dateien per SHA-256 übersprungen. Ein Fortschrittsbalken
  zeigt „x von y“, danach listet ein Ergebnisdialog importiert/Dubletten/
  fehlgeschlagen samt Grund; das Protokoll lässt sich als CSV speichern
  (Quelle/Status/Ziel/Grund, Semikolon, UTF-8-BOM für Excel).

## Installation

Fertige Builds liegen unter **[Releases → latest](https://github.com/DrGonzales/epuby/releases/latest)**
(werden bei jedem Push auf `main` automatisch ersetzt; ohne Installer und unsigniert –
beim ersten Start ggf. eine Sicherheitswarnung des Systems bestätigen):

| Download | Plattform |
|---|---|
| `epuby-linux-x86_64` | Linux x86_64 (gebaut auf Ubuntu 22.04, GTK 3) |
| `epuby-windows-x86_64.exe` | Windows 10/11 x64 |

**Linux:**

```bash
chmod +x epuby-linux-x86_64
./epuby-linux-x86_64
```

Auf einem frischen System müssen ggf. GTK 3 und WebKit2GTK vorhanden sein
(Grafik-Bibliotheken, siehe `KONZEPT.md`).

**Windows:** `epuby-windows-x86_64.exe` herunterladen und starten. Die Datei ist
nicht signiert – SmartScreen meldet „Unbekannter Herausgeber“ → „Weitere
Informationen“ → „Trotzdem ausführen“. Voraussetzung ist die WebView2-Runtime
(auf Windows 10/11 in der Regel vorinstalliert, sonst bei Microsoft nachinstallieren).

Beide Builds legen Daten und Konfiguration unter `~/epuby/` an (unter Windows
`%USERPROFILE%\epuby`, z. B. `C:\Users\<Name>\epuby`) – Details unter
[Konfiguration](#konfiguration) und [Datenablage](#datenablage).

## Wie wird es benutzt?

Aus dem Quellcode (für Entwicklung und eigene Builds):

Voraussetzungen: Python ≥ 3.10 (empfohlen: 3.12), Linux oder Windows.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .
epuby                            # startet die Desktop-App (alternativ: python epuby.py)
```

Beim **ersten Start**:

1. wird `~/epuby/config.toml` mit Defaults angelegt,
2. werden vorhandene Projektdaten (`data/`, `archive/` im Projektordner) einmalig
   nach `~/epuby` migriert (nur wenn das Ziel noch leer ist),
3. startet die App mit Archiv-Sync, Suche und Cover-Grid.

### Konfiguration

Reihenfolge der Konfigdatei: `EPUBY_CONFIG` (Umgebungsvariable) →
`epuby.toml` im Projektordner (portabler Modus) → `~/epuby/config.toml` (Default).

```toml
[paths]
db = "~/epuby/db"            # library.db, covers/, reader-Cache
archive = "~/epuby/archive"  # EPUB-Sammlung (Quelle der Wahrheit)
export = "~/epuby/export"    # Default-Ziel für Exporte
```

Relative Pfade gelten relativ zur Konfigdatei, `~` wird expandiert.
**Portabel** (alles im Projektordner, z. B. auf einem USB-Stick): eine `epuby.toml`
neben die App legen und relative Pfade setzen (`db = "data"`, `archive = "archive"`,
`export = "export"`).

### Datenablage

| Ort | Inhalt |
|---|---|
| `~/epuby/db/library.db` | Metadaten, FTS5-Index, Einstellungen |
| `~/epuby/db/covers/` | Cover-Cache (aus den EPUBs extrahiert) |
| `~/epuby/db/reader/` | Entpackte EPUBs für den Lesemodus |
| `~/epuby/archive/` | EPUB-Dateien („Titel - Autor.epub“) |
| `~/epuby/archive/.trash/` | Papierkorb (gelöschte Bücher, wiederherstellbar) |
| `~/epuby/export/` | Default-Ziel für Exporte |

### Backup & Restore

Die AppBar hat ein Sicherungsmenü. **Sicherung erstellen** schreibt ein ZIP mit
einer konsistenten Datenbank (SQLite-Backup-API, WAL-sicher), `covers/`, dem
Archiv und einer Referenz der Konfiguration. Nicht enthalten sind der
Reader-Cache (wird neu erzeugt) und `.trash/` (wird beim Restore des lokalen
Papierkorbs erhalten). **Sicherung wiederherstellen** prüft das Manifest und die
Datenbank, fragt nach und ersetzt DB, Cover und Archiv; die lokale
Konfiguration bleibt unverändert, die Bibliothek wird ohne Neustart neu geladen.

Ohne GUI geht das auch:

```bash
epuby -backup ~/epuby/backup.zip           # vorhandene Datei nur mit --force
epuby -restore ~/epuby/backup.zip          # App vorher schließen
```

Die Sicherung lässt sich gefahrlos bei laufender App erstellen; für den
Restore per CLI muss die App beendet sein (Windows-Dateisperren).

## Wie kann es geklont und selbst gebaut werden?

```bash
git clone <repo-url> epuby
cd epuby
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"          # inkl. ruff (Lint/Format)

python -m unittest discover -s tests   # Tests (122)
ruff check .                     # Lint
ruff format --check .            # Format-Check

epuby                            # App starten
```

- Die Kernlogik (`epuby/core`, `epuby/db`) ist framework-unabhängig und nur mit
  Standardbibliothek + `markdownify`/`beautifulsoup4` gebaut; die UI liegt in `epuby/ui`.
- Tests laufen ohne Fenster (headless), UI-Module werden per Smoke-Test geprüft.
- **Packaging als Single-Binary** (Meilenstein M5, erledigt): PyInstaller via
  `scripts/build_desktop.py` (durch `flet pack`), gebaut für Linux und Windows in
  der GitHub-Release-Pipeline. Daten liegen bewusst außerhalb der Binary
  (`~/epuby` bzw. portabel per Konfig).

### Manuelle GUI-Prüfung

Headless laufen nur Logik- und Import-Tests; diese Punkte nach UI-Änderungen
einmal mit `epuby` prüfen:

1. **Auswahl:** „Auswahl“ in der AppBar → Checkboxen erscheinen; zwei Bücher
   wählen → Leiste zeigt „2 ausgewählt“; Suche/Filter ändern → Auswahl bleibt;
   „Aufheben“ leert sie, Modus verlassen ebenfalls.
2. **Massen-Export:** drei Bücher wählen → „Exportieren …“ → Zielordner; drei
   Kopien liegen dort, die Originale im Archiv sind unverändert, der Snack nennt
   die Anzahl. In der Detailansicht steht „Zuletzt exportiert“.
3. **Gruppen-Edit:** Auswahl → „Bearbeiten“ → nur Tags ausfüllen → alle Bücher
   tragen die Tags, die Serie bleibt unverändert; Suche nach einem Tag findet sie.
4. **Kontextmenü:** Rechtsklick auf eine Kachel ohne Auswahl → Menü;
   „Internet-Suche: Titel“ öffnet den Browser; Rechtsklick auf ein ausgewähltes
   Buch → „Löschen …“ nennt die Anzahl der Auswahl.
5. **Mehrfach-Löschen:** bestätigen → Bücher verschwinden, Dateien liegen in
   `~/epuby/archive/.trash/`; „Abbrechen“ lässt alles unverändert.
6. **Detailansicht:** „Zuletzt exportiert“ zeigt Datum/Uhrzeit bzw. „–“;
   Einzel-Export aktualisiert den Wert sofort.
7. **Filter-Zähler:** Autor-/Sprach-Dropdown zeigen „Wert (n)“, „Alle (n)“ die
   Gesamtzahl; Suche oder der jeweils andere Filter verändert die Zahlen; ein
   gewählter Wert bleibt bei 0 Treffern als „Wert (0)“ ausgewählt.
8. **Import:** „Importieren …“ in der AppBar → Quellordner mit EPUBs wählen →
   Fortschrittsbalken läuft, Bücher erscheinen, Quelle bleibt unverändert; eine
   inhaltsgleiche Kopie wird als Dublette übersprungen, eine defekte Datei als
   fehlgeschlagen gemeldet. Der Ergebnisdialog listet alles mit Grund;
   „Protokoll speichern …“ schreibt eine CSV in den Export-Ordner.
9. **Backup & Restore:** Sicherungsmenü → „Sicherung erstellen …“ → ZIP wählen;
   Snack nennt Bücher/EPUBs/Größe. Danach „Sicherung wiederherstellen …“ →
   gleiche ZIP wählen → Bestätigung → Bibliothek wird neu geladen; Datei in
   `.trash/` und lokale `config.toml` bleiben erhalten.

### Entwicklungs-Workflow (OpenSpec)

Spec-getriebene Entwicklung mit [OpenSpec](https://openspec.dev) (CLI ≥ 2.4,
`npm install -g @fission-ai/openspec`):

- `openspec/specs/` – Baseline-Specs des Ist-Zustands (9 Fähigkeiten, z. B.
  `library-sync`, `export`, `reader`); Anforderungen mit WHEN/THEN-Szenarien.
- `openspec/changes/` – geplante Änderungen als Proposal + Spec-Deltas + Design +
  Tasks; fertig implementierte Changes werden archiviert und mergen ihre Deltas
  in die Specs.
- `openspec/config.yaml` – Projektkontext und Regeln für die Artefakte.
- Skills in `.agents/skills/` (OpenCode): `/openspec-propose`,
  `/openspec-apply-change`, `/openspec-archive-change` u. a.
- Nützlich: `openspec view` (Dashboard), `openspec list`, `openspec validate --all`.

Aktuell: `add-selection-workflows` (Mehrfachauswahl, Massen-Export,
Gruppen-Meta-Edit, Kontextmenü + Internet-Suche, Export-Vermerk),
`add-filter-counts` (Facetten-Zähler) und `add-import-ui` (Ordnerimport mit
SHA-256-Dublettenprüfung) sind implementiert und archiviert; die Deltas sind in
den Baseline-Specs (9 Fähigkeiten).

### Commit-Konvention (Git)

Es werden [Conventional Commits](https://www.conventionalcommits.org) verwendet:
`<typ>(<scope>): <Beschreibung>` (Imperativ, ≤ 72 Zeichen).

- Typen: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `perf`, `build`, `ci`
- Scopes optional, z. B. `core`, `db`, `ui`, `reader`, `config`, `openspec`
- Breaking Changes: `feat!:` oder `BREAKING CHANGE:`-Footer
- Ein Commit pro abgeschlossener Task-Gruppe; Tests + ruff laufen vor jedem Commit
- Beispiele: `feat(ui): Mehrfachauswahl mit Auswahl-Leiste`,
  `fix(core): Archiv-Ordner bei Bedarf anlegen`

Persönliche Bibliotheksdaten (`archive/`, `data/`) sind
per `.gitignore` ausgeschlossen.

### Projektstruktur

```
epuby/
├── epuby/
│   ├── core/        # epub.py (Metadaten/Cover), library.py (Sync/Export/Löschen),
│   │                # naming.py, reader.py (Markdown-Lesemodus), config.py
│   ├── db/          # schema.sql, repository.py (SQLite + FTS5)
│   └── ui/          # app.py, context.py, theme.py
│       ├── views/   # library (Raster/Liste), detail, reader
│       └── components/  # books (Cover/Karte/Zeile), context_menu, splash
├── epuby.py         # App-Starter (python epuby.py)
├── tests/           # unittest (core, db, config, ui-smoke)
├── resources/       # Jahreszeiten-Bilder für den Splashscreen
└── KONZEPT.md       # Anforderungen, Framework-/DB-Prüfung, Roadmap, Stand
```

### Tech-Stack

[Flet](https://flet.dev) 1.1.4 (Material 3, Dark Mode) · SQLite/FTS5 (`sqlite3`) ·
`markdownify` + `BeautifulSoup` für den Lesemodus · `ruff` für Lint/Format.
