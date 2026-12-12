# epuby – Todos (priorisiert am 12.12.2026)

Reihenfolge-Logik: Fundament → Quick Wins & UX → Workflows → Reader → Datenabhängiges.
Aufwand: **S** = klein · **M** = mittel · **L** = groß. `(orig #n)` = Nummer aus der ursprünglichen Liste.

## Phase A – Fundament (blockiert alles Weitere)

- [x] **1 · Python-Umgebung** (S) – ✅ 12.12.2026: `pyproject.toml` (setuptools, editable installiert) mit gepinnten Dependencies `flet[all]==1.1.4`, `markdownify==1.2.4`, `beautifulsoup4==4.15.0`; Entry-Points `epuby` (App, via `epuby/__main__.py`) und `epuby-import` (CLI). Tests laufen (15/15). *(orig #1)*
- [x] **2 · Best Practices für Python** (S) – ✅ 12.12.2026: ruff (Lint + Format, dev-Extra `pip install -e ".[dev]"`), Type-Hints im Core/Repository/Reader, Logging statt print (Core; CLI-Prints bleiben Nutzer-Ausgabe). `ruff check .` und `ruff format --check .` sauber. *(orig #3)*
- [x] **3 · Saubere, modulare Architektur – UI** (M) – ✅ 12.12.2026: `prototype.py` aufgeteilt in `epuby/ui/` (app.py, context.py, theme.py, views/: library/detail/reader, components/: books) gemäß KONZEPT §4. `prototype.py` ist nur noch ein Kompatibilitäts-Shim; Start via `epuby`. Headless Smoke-Tests für alle Module + Control-Konstruktion. *(orig #4)*
- [x] **4 · Konfigdatei** (S–M) – ✅ 12.12.2026: `epuby/core/config.py` – TOML-Konfig, Suchreihenfolge `EPUBY_CONFIG` → `<Projekt>/epuby.toml` (portabel) → `~/epuby/config.toml` (Default, wird bei Erststart kommentiert erzeugt). Defaults `~/epuby/db`, `~/epuby/archive`, `~/epuby/export`; Export-Dialog startet im konfigurierten Export-Pfad. Einmalige, idempotente Migration der alten Projektdaten (`data/`, `archive/`) beim App-Start bzw. CLI-Import ohne `--archive-dir`. Tests: `tests/test_config.py`. *(orig #12)*
- [x] **4a · Starter-Umbenennung** (S) – ✅ 12.12.2026: `epuby.py` ist der neue Repo-Starter (Nachfolger von `prototype.py`); `prototype.py` bleibt übergangsweise als deprecated Shim (Entfernung siehe „Quer laufend"). Entry-Point `epuby` unverändert; `epuby.py` wird nicht installiert (Package `epuby/` gewinnt beim Import vor der Datei – per Test abgesichert). *(Nutzerwunsch 12.12.)*

## Phase B – Quick Wins & UX (sichtbarer Nutzen, geringes Risiko)

- [x] **5 · README.md** (S) – ✅ 12.12.2026: „Was macht es", „Wie wird es benutzt" (Start, Konfig, portabler Modus, CLI, Datenablage), „Wie kann es geklont und selbst gebaut werden" (Setup, Tests, Lint, Packaging-Hinweis M5) + Projektstruktur/Tech-Stack. In `pyproject.toml` verlinkt. *(orig #7)*
- [x] **6 · Rasteransicht-Layout fixen** (S) – ✅ 12.12.2026: Ursache war fixe Cover-Höhe (218 px) + Kachelhöhe aus Aspect-Ratio → bei schmalen Spalten lief Text über die Ränder. Cover jetzt `expand=True` (füllt Restplatz), Textblock fix – Überlauf unmöglich; Jahr mit Ellipsis bei Platzmangel. **Nach Feedback:** Cover zentriert (Column-Default `START` war die Ursache → `STRETCH` + `Alignment.CENTER`). *(orig #11)*
- [x] **7 · Übersichtskacheln & Liste luftiger** (S) – ✅ 12.12.2026: Kacheln 195→220 px, Abstand 14→18, Padding 16, Text leicht größer (Titel 14, Autor 12); Listen-Cover 42×62→56×84, Zeilenabstand 4. **Nach Feedback noch luftiger:** Kacheln 230 px, Abstand 22, Padding 20, Text-Padding 14; Liste spacing 6 + content_padding, Toolbar/Footer-Padding 20. *(orig #8)*
- [x] **8 · Detailansicht-Layout** (M) – ✅ 12.12.2026: Dialog 780→880 px, Cover 200×300, Metadaten-Spalte höher (480) + längere Beschreibung (600 Zeichen). Buttons unten: Löschen (links, rot) mit Rückfrage-Dialog → `Library.delete()` verschiebt EPUB in Papierkorb `archive/.trash/` (Sync ignoriert ihn, wiederherstellbar) und entfernt DB-Eintrag; rechts Zurück, Exportieren, Lesen, Speichern. Tests für Löschen + Kollision. **Nach Feedback:** 920 px, Cover 220×330, Metadaten-Höhe dynamisch (Fensterhöhe − 230, 360–640 px) → Scrollleiste erst bei Bedarf; Buttons als explizite Reihe am Content-Ende (actions-Overflow umgangen). *(orig #19)*
- [x] **9 · Splashscreen** (S) – ✅ 12.12.2026: `epuby/ui/components/splash.py` – „Happy reading" + Jahreszeiten-Bild (meteorologische Monate, `resources/*.png` wird in den Asset-Ordner kopiert). Overlay blendet nach 2 s oder Klick aus; in `app.py` verdrahtet. Tests für Saison-Logik + Overlay. *(orig #5)*

## Phase C – Workflows vervollständigen (M3/M4-Reste)

> Spec-getrieben via OpenSpec: Change `add-selection-workflows` (Proposal/Specs/Design/Tasks ✅, Review ausstehend) deckt **10–13** ab. Todos 14–16 folgen als eigene Changes.

- [ ] **10 · Mehrfachauswahl** (L) – für Export und Gruppen-Metadaten-Änderung. Größte Workflow-Lücke; Auswahl-Infrastruktur ist Voraussetzung für 11. *(orig #9)*
- [ ] **11 · Kontextmenü** (M) – Export, Löschen, Meta-Edit von übergreifenden Tags; baut auf 10 auf. *(orig #17)*
- [ ] **12 · Internet-Suche** (S) – nach Titel oder Autor per Kontextmenü (`webbrowser.open` mit Such-URL); gleich mit 11 bauen. *(orig #16)*
- [ ] **13 · „Zuletzt exportiert"-Vermerk** (S) – DB-Feld, beim Export setzen, sichtbar in der Detailansicht (8); hängt an 10. *(orig #10)*
- [ ] **14 · Import-UI** (M) – Menü-Buttons für Import, Ordnerauswahl, Import aller EPUBs, Duplikatprüfung (SHA-256 im Core vorhanden). Bei sicherer Dublette nur Hinweistext, kein Import. *(orig #18)*
- [ ] **15 · Sprachcodes normalisieren** (S–M) – `de`/`de-DE`/`deu`/`ger` → „Deutsch" gruppieren. Normalisierung beim Import + einmalige Migration; macht den Sprachfilter erst sinnvoll. Offener Datenqualitäts-Punkt aus KONZEPT §9. *(orig #13)*
- [ ] **16 · Filter mit Anzahl** (S) – z. B. Autor-Name und Anzahl der Einträge anzeigen (Facetten-Zähler aus DB, in KONZEPT schon vorgesehen). *(orig #15)*

## Phase D – Reader (größter Brocken, bewusst spät)

- [ ] **17 · Lesefenster-Umbau** (L) – mehr an E-Book-Reader orientiert: weißer Hintergrund, schwarzer Text, Temperatur des Hintergrunds von kalt nach warm anpassbar, **Seite umblättern statt Scrollen**. ⚠ Paginierung ist das technisch riskanteste Item (Flet-Markdown hat keine native Paginierung) – erst Spike/Prototyp (kapitelweise „Seiten" oder texthöhenbasierte Aufteilung), dann Entscheidung. Hintergrund/Farbtemperatur ist leicht (MarkdownStyleSheet). *(orig #20)*
- [ ] **18 · Zen-Modus** (M) – für Reader und Verwaltung; hängt an 17 und der Verwaltungs-UI – erst danach. *(orig #21)*

## Phase E – datenabhängig

- [ ] **19 · Genre-Filter** (M) – Testbücher haben wahrscheinlich keine Genre-Tags → Filter wäre leer. Braucht erst Mapping (Subjects → Genre) oder manuelles Taggen, wofür Massen-Edit (10) die Vorarbeit ist. Deshalb zuletzt. *(orig #14)*

## Quer laufend (kein eigener Rang)

- [ ] **Unit-Tests für zentrale Komponenten** – 15 Tests existieren bereits (Repository, Library, EPUB, Reader, CLI-Import). Zu jedem neuen Core-Feature (Konfig, Normalisierung, Massen-Export, Export-Tracking, Reader-Paginierung) Tests mitliefern. *(orig #6)*
- [ ] **prototype.py-Shim entfernen** (S) – Folgetask aus 4a nach Übergangszeit; Verweise in README/KONZEPT bereinigen, Smoke-Test anpassen.

## Entscheidung / optional

- [x] **openspec-Integration** – ✅ 12.12.2026: OpenSpec CLI 2.4.0 (npm, Telemetrie aus), `openspec init --tools opencode --scope project` → Skills in `.agents/skills/` (im Harness registriert), Projektkontext + Regeln in `openspec/config.yaml`. Baseline: 8 Specs unter `openspec/specs/` (Ist-Zustand, valide). Erster Change `add-selection-workflows` (todos 10–13) mit Proposal/Specs/Design/Tasks fertig und valide – **bereit für Review**, Implementierung erst nach Freigabe (`/openspec-apply-change`). *(orig #2)*
