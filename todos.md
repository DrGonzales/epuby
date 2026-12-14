# epuby – Todos (priorisiert am 14.12.2026)

Reihenfolge-Logik: Fundament → Quick Wins & UX → Workflows → Reader → Datenabhängiges → Alltag & Release.
Aufwand: **S** = klein · **M** = mittel · **L** = groß. `(orig #n)` = Nummer aus der ursprünglichen Liste.

## Phase A – Fundament (blockiert alles Weitere)

- [x] **1 · Python-Umgebung** (S) – ✅ 12.12.2026: `pyproject.toml` (setuptools, editable installiert) mit gepinnten Dependencies `flet[all]==1.1.4`, `markdownify==1.2.4`, `beautifulsoup4==4.15.0`; Entry-Point `epuby` (App, via `epuby/__main__.py`). Tests laufen (15/15). *(orig #1)*
- [x] **2 · Best Practices für Python** (S) – ✅ 12.12.2026: ruff (Lint + Format, dev-Extra `pip install -e ".[dev]"`), Type-Hints im Core/Repository/Reader, Logging statt print (Core; CLI-Prints bleiben Nutzer-Ausgabe). `ruff check .` und `ruff format --check .` sauber. *(orig #3)*
- [x] **3 · Saubere, modulare Architektur – UI** (M) – ✅ 12.12.2026: `prototype.py` aufgeteilt in `epuby/ui/` (app.py, context.py, theme.py, views/: library/detail/reader, components/: books) gemäß KONZEPT §4. `prototype.py` ist nur noch ein Kompatibilitäts-Shim; Start via `epuby`. Headless Smoke-Tests für alle Module + Control-Konstruktion. *(orig #4)*
- [x] **4 · Konfigdatei** (S–M) – ✅ 12.12.2026: `epuby/core/config.py` – TOML-Konfig, Suchreihenfolge `EPUBY_CONFIG` → `<Projekt>/epuby.toml` (portabel) → `~/epuby/config.toml` (Default, wird bei Erststart kommentiert erzeugt). Defaults `~/epuby/db`, `~/epuby/archive`, `~/epuby/export`; Export-Dialog startet im konfigurierten Export-Pfad. Einmalige, idempotente Migration der alten Projektdaten (`data/`, `archive/`) beim App-Start bzw. CLI-Import ohne `--archive-dir`. Tests: `tests/test_config.py`. *(orig #12)*
- [x] **4a · Starter-Umbenennung** (S) – ✅ 12.12.2026: `epuby.py` ist der neue Repo-Starter (Nachfolger von `prototype.py`); `prototype.py` bleibt übergangsweise als deprecated Shim (Entfernung siehe „Quer laufend"). Entry-Point `epuby` unverändert; `epuby.py` wird nicht installiert (Package `epuby/` gewinnt beim Import vor der Datei – per Test abgesichert). *(Nutzerwunsch 12.12.)*

## Phase B – Quick Wins & UX (sichtbarer Nutzen, geringes Risiko)

- [x] **5 · README.md** (S) – ✅ 12.12.2026: „Was macht es", „Wie wird es benutzt" (Start, Konfig, portabler Modus, CLI, Datenablage), „Wie kann es geklont und selbst gebaut werden" (Setup, Tests, Lint, Packaging-Hinweis M5) + Projektstruktur/Tech-Stack. In `pyproject.toml` verlinkt. *(orig #7)*
- [x] **6 · Rasteransicht-Layout fixen** (S) – ✅ 12.12.2026: Ursache war fixe Cover-Höhe (218 px) + Kachelhöhe aus Aspect-Ratio → bei schmalen Spalten lief Text über die Ränder. Cover jetzt `expand=True` (füllt Restplatz), Textblock fix – Überlauf unmöglich; Jahr mit Ellipsis bei Platzmangel. **Nach Feedback:** Cover zentriert (Column-Default `START` war die Ursache → `STRETCH` + `Alignment.CENTER`). *(orig #11)*
- [x] **7 · Übersichtskacheln & Liste luftiger** (S) – ✅ 12.12.2026: Kacheln 195→220 px, Abstand 14→18, Padding 16, Text leicht größer (Titel 14, Autor 12); Listen-Cover 42×62→56×84, Zeilenabstand 4. **Nach Feedback noch luftiger:** Kacheln 230 px, Abstand 22, Padding 20, Text-Padding 14; Liste spacing 6 + content_padding, Toolbar/Footer-Padding 20. *(orig #8)*
- [x] **8 · Detailansicht-Layout** (M) – ✅ 12.12.2026: Dialog 780→880 px, Cover 200×300, Metadaten-Spalte höher (480) + längere Beschreibung (600 Zeichen). Buttons unten: Löschen (links, rot) mit Rückfrage-Dialog → `Library.delete()` verschiebt EPUB in Papierkorb `archive/.trash/` (Sync ignoriert ihn, wiederherstellbar) und entfernt DB-Eintrag; rechts Zurück, Exportieren, Lesen, Speichern. Tests für Löschen + Kollision. **Nach Feedback:** 920 px, Cover 220×330, Metadaten-Höhe dynamisch (Fensterhöhe − 230, 360–640 px) → Scrollleiste erst bei Bedarf; Buttons als explizite Reihe am Content-Ende (actions-Overflow umgangen). *(orig #19)*
- [x] **9 · Splashscreen** (S) – ✅ 12.12.2026, Feinschliff 14.12.2026: `epuby/ui/components/splash.py` – großes Jahreszeiten-Bild (meteorologische Monate, `resources/*.png` → Asset-Ordner) mit knackigem Saison-Slogan (`SLOGANS`) statt „Happy reading“; Bildgröße skaliert mit dem Fenster (≈ 68 % der kleineren Kante, 360–680 px). Overlay blendet nach 2 s oder Klick aus. Sommer-Bild als Anwendungs-Icon: `set_app_icon` setzt das Fenster-Icon, `scripts/build_desktop.py` gibt `--icon` (Windows `.ico`, sonst `.png`). Tests für Saison-Logik, Slogans, Overlay und Icon. *(orig #5)*

## Phase C – Workflows vervollständigen (M3/M4-Reste)

> Spec-getrieben via OpenSpec: Change `add-selection-workflows` deckt **10–13** ab
> und ist implementiert + archiviert. **14** (`add-import-ui`) und **16**
> (`add-filter-counts`) sind ebenfalls umgesetzt und archiviert; **15** wurde
> bewusst übersprungen.

- [x] **10 · Mehrfachauswahl** (L) – ✅ 12.12.2026: Auswahl-Modus in `LibraryView` (`select_mode` + ID-Menge, Checkboxen an Kacheln/Zeilen, Auswahl-Leiste mit Anzahl). Massen-Export per Ordner-Dialog (`Library.copy_books`/`export_many`, Kollisionsnummerierung, Teilausfall-Handling, Fortschritt + Snack), Gruppen-Edit für Serie/Tags (nur ausgefüllte Felder, Tags ersetzen), Mehrfach-Löschen mit gemeinsamer Rückfrage → `.trash/`. Auswahl überlebt Suche/Filter/Ansichtswechsel, Prune bei Refresh. Tests: `tests/test_epuby.py`, `tests/test_ui_smoke.py`. *(orig #9)*
- [x] **11 · Kontextmenü** (M) – ✅ 12.12.2026: `epuby/ui/components/context_menu.py` (nativer `ft.ContextMenu`) auf Kacheln/Zeilen: Exportieren, Löschen, Serie/Tags bearbeiten, Internet-Suche. Scope-Regel: Buch ∈ Auswahl → Aktion auf gesamte Auswahl, sonst Einzelbuch (Einzel-Edit öffnet die Detailansicht). *(orig #17)*
- [x] **12 · Internet-Suche** (S) – ✅ 12.12.2026: Menüeinträge „Internet-Suche: Titel“/„Autor“ öffnen Google per `webbrowser.open` (URL-quotiert). *(orig #16)*
- [x] **13 · „Zuletzt exportiert“-Vermerk** (S) – ✅ 12.12.2026: DB-Spalte `last_exported_at` (idempotente Migration für Alt-DBs), `Repository.mark_exported`, gesetzt bei Einzel- und Massen-Export; Detailansicht zeigt lokale Zeit bzw. „–“, aktualisiert sich nach Einzel-Export. *(orig #10)*
- [x] **14 · Import-UI** (M) – ✅ 12.12.2026: „Importieren …“ in der AppBar mit Ordnerauswahl (`get_directory_path`), `Library.import_books` kopiert EPUBs im Worker-Thread (Quelle bleibt, Namensschema/Kollisionsnummerierung), SHA-256-Dublettenprüfung gegen Bestand + Batch, Teilausfall pro Datei; danach `sync()` und Refresh, Snack mit Zählern. Change `add-import-ui`. *(orig #18)*
- [/] **15 · Sprachcodes normalisieren** (S–M) – `de`/`de-DE`/`deu`/`ger` → „Deutsch" gruppieren. Normalisierung beim Import + einmalige Migration; macht den Sprachfilter erst sinnvoll. Offener Datenqualitäts-Punkt aus KONZEPT §9. *(orig #13)*
- [x] **16 · Filter mit Anzahl** (S) – ✅ 12.12.2026: `Repository.author_counts`/`language_counts` (Facetten-Scope: Suche + jeweils anderer Filter, `COUNT(DISTINCT id)`) und `count_matching`; Dropdowns zeigen „Wert (n)“/„Alle (n)“, gewählter Wert bleibt bei 0 Treffern. *(orig #15)*

## Phase D – Reader (größter Brocken, bewusst spät)

- [x] **17 · Lesefenster-Umbau** (L) – ✅ 13.12.2026: Reader als eigene Ansicht statt Dialog (zurück zur Bibliothek mit erhaltenem Zustand), zentrierte Lesebreite mit Serif-Typografie, Lesefarbschemata Hell/Sepia/Dunkel plus Temperaturregler, Frontmatter-Start über TOC-Heuristik, Leseposition (Kapitel + Scroll) pro Buch in `reading_positions`, Darstellung in `settings`. Change `improve-reader-comfort`, 101 Tests grün. *(orig #20)*
- [x] **17b · Lesebreite (Textlaufweite)** (S) – ✅ 13.12.2026: Regler 480–900 px (Default 720, Schritt 20) in der Reader-Werkzeugleiste, Wert sofort wirksam und als `reader.line_width` gespeichert. Ersetzt die ursprünglich geplante Paginierung. *(orig Paginierungs-Idee)*
- [ ] **18 · Zen-Modus** (M) – Reader-Teil ✅ 14.12.2026 (Change `add-reader-zen`): AppBar und Werkzeugleiste ausblenden, echtes Vollbild, Einstieg über die Reader-Kopfleiste, Ausstieg über `Esc` und schwebende Schaltfläche, sitzungsbezogen ohne Persistenz. Ausstieg stellt Leisten und vorherigen Vollbildzustand wieder her. Bibliotheks-/Verwaltungs-Zen bleibt offen. *(orig #21)*

## Phase E – datenabhängig

- [ ] **19 · Genre-Filter** (M) – Testbücher haben wahrscheinlich keine Genre-Tags → Filter wäre leer. Braucht erst Mapping (Subjects → Genre) oder manuelles Taggen, wofür Massen-Edit (10) die Vorarbeit ist. Deshalb zuletzt. *(orig #14)*

## Phase F – Alltag & Release (ab 14.12.2026, aus `todo_2`)

- [x] **20 · Autoren-Semantik korrigieren** (S) – ✅ 14.12.2026: Detail-Editor trennt nur noch an `;` (`parse_authors`/`format_authors` in `detail.py`), Komma bleibt Teil des Namens; Label „Autor(en), mit Semikolon getrennt“, Import unverändert. Tests: `DetailAuthorsTest` (Komma-Name, zwei Autoren, Dialog-Roundtrip). Bereits zerrissene Altdaten werden nicht automatisch repariert (manuell). *(todo_2)*
- [x] **21 · Dateiname in der Metadaten-Anzeige** (S) – ✅ 14.12.2026: Die Detailansicht zeigt unter „Datei-Infos“ den Dateinamen und neu zusätzlich den Archivordner (`b.path.parent`, beide kopierbar). Test: `DetailFileInfoTest`. *(todo_2)*
- [x] **23 · Backup & Restore** (M) – ✅ 14.12.2026: ZIP-Sicherung mit konsistenter DB (SQLite-Backup-API), `covers/`, Archiv und `config.toml`-Referenz; `.trash/` und Reader-Cache bleiben draußen. UI-Menü in der AppBar (erstellen/wiederherstellen) mit Formatprüfung, Bestätigung und Neuladen der Bibliothek ohne Neustart; Konfiguration wird nicht überschrieben. CLI: `epuby -backup DATEI` (vorhandene Datei nur mit `--force`) und `epuby -restore DATEI`. Tests: `tests/test_backup.py` (Inhalt, Restore, kaputte/fehlende Manifeste, Pfad-Ausbruch, CLI). *(todo_2)*
- [x] **24 · Import: Fortschritt + Protokoll** (M) – ✅ 14.12.2026: Fortschrittsdialog („x von y: Datei“) während des Worker-Imports (Callback wird per `loop.call_soon_threadsafe` auf den UI-Thread geholt), danach Ergebnisdialog mit importiert/Dubletten/fehlgeschlagen samt Grund und „Protokoll speichern …“ als CSV (Semikolon, UTF-8-BOM; Default `import-YYYYMMDD-HHMMSS.csv` im Export-Ordner). `import_books` liefert zusätzlich `entries` (Quelle/Status/Ziel/Grund); `import_csv` erzeugt den Text. Tests: Fortschritt-Callback, CSV-Inhalt, Ergebnisdialog, Speichern-Dialog. *(todo_2)*
- [ ] **25 · Datenleichen & Wartung** (M) – **Entscheidung 14.12.:** Wartungsdialog mit Vorschau und Bestätigung. Bestand: verwaiste Cover (Dateien ohne DB-Verweis), Reader-Cache-Verzeichnisse ohne passenden `stem_size_mtime`-Schlüssel, `.trash` (Anzahl/Größe, optional leeren), DB-Abgleich (fehlende Dateien entfernen = `sync`, fehlende Cover neu extrahieren). Bericht mit freigegebenen Bytes. `reading_positions` ist per Cascade sauber. *(todo_2)*
- [ ] **26 · Linux/Windows-Härtung** (M) – **Entscheidung 14.12.:** CI + Checkliste, Fixes nach Befund. Neue CI für `main`/PRs (ruff + Tests), Windows-Matrix behalten; manuelle Checkliste (Start des Builds, Pfade mit Umlauten/Leerzeichen, externe Öffnung, Import/Export-Dialoge, Vollbild/Zen, Konfig-Pfade, lange Dateinamen). Bekannte Befunde werden zuerst behoben. *(todo_2)*
- [ ] **27 · Release über Tags** (M) – **Entscheidung 14.12.:** Push von `vX.Y.Z` baut das versionierte Release und aktualisiert zusätzlich „latest“; `main` löst keinen Release mehr aus, sondern nur CI (26). Workflow: Tag-Trigger, Check `Tag == pyproject.version`, Assets versioniert benennen, Release-Notes; Version-Bump-Prozess in README dokumentieren. *(todo_2)*
- [ ] **22 · About-Dialog** (S) – **Reihenfolge 14.12.: nach 27 (Release)**, damit Version/Build-Angaben schon aus dem Tag-Release stammen. AppBar-Menü/Info: App-Version (`importlib.metadata`, Fallback `0.1.0`), Flet/Python-Version, DB-/Archiv-Pfad, Lizenz (Apache 2.0), GitHub-Link, kurzer Danke-Text. Headless-Test für Versions-/Pfadaufbau. *(todo_2)*

## Quer laufend (kein eigener Rang)

- [ ] **Unit-Tests für zentrale Komponenten** – 125 Tests existieren (Repository, Library, EPUB, Reader/Frontmatter, Konfig, Backup/Restore, UI-Auswahl/Export/Dialoge/Import/Facetten/Lesedesign/Zen). Zu jedem neuen Core-Feature (Normalisierung, Reader-Lesebreite) Tests mitliefern. *(orig #6)*
- [x] **prototype.py-Shim entfernen** (S) – ✅ 12.12.2026: `prototype.py` gelöscht; Smoke-Test prüft nur noch `epuby.py` und den Entry-Point; Verweise in README/KONZEPT/pyproject bereinigt.

## Entscheidung / optional

- [x] **openspec-Integration** – ✅ 12.12.2026: OpenSpec CLI 2.4.0 (npm, Telemetrie aus), `openspec init --tools opencode --scope project` → Skills in `.agents/skills/` (im Harness registriert), Projektkontext + Regeln in `openspec/config.yaml`. Baseline: 8 Specs unter `openspec/specs/` (Ist-Zustand, valide). Erster Change `add-selection-workflows` (todos 10–13) implementiert und archiviert; Deltas in die Baseline gemergt. *(orig #2)*
