# Tasks

## 1. Framework-freie Autor:innen-Logik

- [x] 1.1 `epuby/core/authors.py` anlegen und `parse_authors`/`format_authors` aus
  `epuby/ui/views/detail.py` dorthin verschieben; in `detail.py` importieren und unter
  den bisherigen Namen verfügbar halten. Verifikation: bestehende Tests
  `DetailAuthorsTest` unverändert grün (`from epuby.ui.views.detail import …`).
- [x] 1.2 In `epuby/core/authors.py` Signatur/Variantenerkennung (Komma-Form,
  Groß-/Kleinschreibung, Satzzeichen, Akzente), `convert_author_name`,
  `author_name_options`, Listenhelfer für Umbenennen/Anhängen ohne Dubletten und
  `updated_author_sort` implementieren; `tests/test_authors.py` mit Tabellenfällen
  (Komma/Normalform, Einzelwort, Multi-Wort, Reihenfolge, Dedupe/Sortierung, `author_sort`)
  anlegen. Verifikation: `.venv/bin/python -m unittest tests.test_authors` grün.
- [x] 1.3 Gesamtlauf `.venv/bin/python -m unittest discover -s tests` und
  `.venv/bin/ruff check .` + `.venv/bin/ruff format --check .`; dann Commit, z. B.
  `feat(core): Autor:innen-Logik für Varianten und Umbenennung`.

## 2. Datenbank und Bibliotheks-Service

- [x] 2.1 `Repository.rename_author(old, new)` implementieren: exakte Treffer über
  `json_each(authors)`, Ersetzen mit Dublettenvermeidung, `author_sort`-Pflege in einer
  Transaktion (`with self.conn`), FTS per Trigger, Rückgabe der Anzahl; leere/identische
  Namen als No-op. Tests in `tests/test_epuby.py` für mehrere Bücher, Dubletten,
  unberührte andere Autoren, FTS neu/alt, `author_counts` und Rollback per
  fehlerauslösendem SQLite-Trigger. Verifikation: `unittest tests.test_epuby` grün.
- [x] 2.2 `Library.rename_author` ergänzen (inkl. EPUB-Hash unverändert) und
  `save_edits_many(..., authors=None, replace_authors=False)` um Autor:innen erweitern:
  Default Hinzufügen ohne Dubletten, explizites Ersetzen, leere Eingabe No-op,
  tatsächlich geänderte Bücher zählen, `author_sort` mitführen. Tests für
  Hinzufügen/Ersetzen/leer/Idempotenz/`author_sort`/FTS und unveränderte EPUB-Datei
  ergänzen. Verifikation: `unittest tests.test_epuby` grün.
- [x] 2.3 Gesamtlauf `unittest discover -s tests` + ruff; Commit, z. B.
  `feat(core): atomare Autoren-Umbenennung und Gruppen-Edit für Autor:innen`.

## 3. UI: Dialog zum Vereinheitlichen von Autor:innen-Namen

- [x] 3.1 `epuby/ui/components/author_rename.py` mit `open_author_rename_dialog(ctx,
  on_renamed=None)` bauen: leerer Bestand → Snack; Dialog mit Quell-Dropdown,
  Ziel-Dropdown aus `author_name_options`, Hinweistext bei fehlenden Zielen,
  Vorschau-Liste (`lib.books(author=old)`), deaktivierter Umbenennen-Aktion,
  Bestätigungsdialog mit Anzahl/Namen und DB-only-Hinweis, Fehlerpfad mit offen
  bleibendem Dialog; `_update` nur bei `parent is not None`. Verifikation:
  Import-Smoke und neue Headless-Tests.
- [x] 3.2 Toolbar-Einstieg in `LibraryView`: `IconButton(Icons.MANAGE_ACCOUNTS,
  tooltip="Autor:innen-Namen vereinheitlichen …")` neben der Sortierung; Callback
  aktualisiert bei aktivem altem Autorfilter auf den neuen Namen und refresht
  Filter/Liste; Erfolgs-Snack mit Anzahl. `tests/test_ui_smoke.py` um Fälle für
  Einstieg, leere Bibliothek, Quell-/Zielauswahl inkl. Umwandlung/fehlender Optionen,
  Vorschau, deaktivierte Aktion, Bestätigung/Abbruch, Erfolg mit Filterfolge und
  Fehlerpfad erweitern. Verifikation: `unittest tests.test_ui_smoke` grün.
- [x] 3.3 Gesamtlauf `unittest discover -s tests` + ruff; Commit, z. B.
  `feat(ui): Dialog zum Vereinheitlichen von Autor:innen-Namen`.

## 4. UI: Autor:innen im Gruppen-Metadaten-Edit

- [x] 4.1 `_edit_books` in `epuby/ui/views/library.py` erweitern: Dialogtitel
  „Metadaten bearbeiten (N ausgewählt)“, Kontextmenü-Eintrag „Metadaten bearbeiten …“,
  Feld „Autor:innen, mit Semikolon getrennt (leer = unverändert)“ (Vorbefüllung nur
  bei identischer Liste über die Auswahl), Checkbox „Bestehende Autor:innen ersetzen“
  (Default aus) mit roter Warnung und zusätzlicher Bestätigung vor dem Ersetzen;
  nichtleere Autor:innen via `save_edits_many` anwenden, leere Felder unverändert
  lassen. Bestehende Smoke-Tests auf neue Labels/Feldindizes anpassen. Verifikation:
  `unittest tests.test_ui_smoke` grün.
- [x] 4.2 UI-Smoke-Tests ergänzen: Hinzufügen als Default, keine Dubletten, Zählung
  geänderter Bücher/„Keine Änderung“, Ersetzen-Warnung und -Bestätigung, Abbruch der
  Rückfrage, leere Eingabe mit gesetzter Option, `author_sort`/FTS nach Gruppen-Edit,
  Kontextmenü-Label. Verifikation: `unittest tests.test_ui_smoke` grün.
- [x] 4.3 Gesamtlauf `unittest discover -s tests` + ruff; Commit, z. B.
  `feat(ui): Autor:innen im Gruppen-Metadaten-Edit`.

## 5. Dokumentation und Abschluss

- [x] 5.1 `README.md`: Funktionsbeschreibung um Autor:innen-Vereinheitlichung
  (Variantenvorschläge, Vorschau, Bestätigung, nur DB) und Gruppen-Metadaten-Edit
  (Hinzufügen als Standard, Ersetzen mit Warnung/Rückfrage) ergänzen; manuellen
  GUI-Prüfpunkt kurz notieren. Verifikation: Text nennt die tatsächlichen Labels und
  keine veraltete „nur Serie/Tags“-Aussage.
- [x] 5.2 `todos.md` 29 und 30 auf `[x]` setzen mit Kurzsummary (Tests, Verhalten,
  Changename), Phasenkopf/Reihenfolge prüfen; `KONZEPT.md` §9 (Umsetzungsstand,
  Offene Datenqualität-Punkte) und §11 (M4-/Autoren-Zeile) aktualisieren. Verifikation:
  keine offenen „Autorenformate vereinheitlichen“-Aussage mehr; Verweise stimmen.
- [x] 5.3 Gesamtlauf `.venv/bin/python -m unittest discover -s tests` +
  `.venv/bin/ruff check .` + `.venv/bin/ruff format --check .` +
  `openspec validate add-author-management --strict`; Commit, z. B.
  `docs: Todo 29 und 30 abgeschlossen - Autor:innen-Verwaltung`.

## Workflow follow-up

- Change nach Review und Implementierung archivieren (`openspec archive
  add-author-management`) und Spec-Deltas in die Baseline mergen.
- Danach `KONZEPT.md` Baseline-Spec-Zahl/Testzahl prüfen und bei Bedarf im
  Archivierungs-Commit nachziehen.
