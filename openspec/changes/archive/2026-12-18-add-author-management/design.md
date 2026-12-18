# Design

## Context

Siehe `proposal.md` (Why) und die Deltas unter `specs/`. Der aktuelle Stand:

- Autorennamen liegen als JSON-Liste in `books.authors`; `books_fts` wird per Trigger
  (`books_au`) bei jedem `UPDATE` synchron gehalten. `Repository.authors()` liefert alle
  vorkommenden Namen, `author_counts()` zählt exakte Werte, `_where(author=…)` filtert
  exakt über `json_each(b.authors)`.
- `Library.save_edits()` setzt `author_sort` auf den ersten Namen; der Import nutzt
  `file-as` aus dem EPUB, sonst den ersten Namen. `Repository.update_book()` committet
  pro Aufruf, `Library.save_edits_many()` wendet Serie/Tags auf alle IDs an.
- `detail.py` enthält `parse_authors`/`format_authors` (Semikolon-Semantik seit Todo 20).
- `LibraryView._edit_books()` öffnet „Serie/Tags bearbeiten“ (Serie, Tags; Vorbefüllung
  nur bei einheitlichem Wert), das Kontextmenü heißt „Serie/Tags bearbeiten …“.
- Flet 1.1.4: Dialoge über `page.show_dialog`/`pop_dialog`, Dropdown-Optionen über
  `ft.dropdown.Option`, headless Tests über Stub-Pages und direkte Control-Eigenschaften.

## Goals / Non-Goals

**Goals:**

- Eine framework-freie, testbare Autor:innen-Logik für Parsen/Formatieren,
  Varianten-Erkennung, Namensumwandlung, Dublettenvermeidung und `author_sort`-Pflege.
- Kontrollierte, atomare Umbenennung in der DB über eine deterministische,
  vorhersehbare Heuristik – ohne Fuzzy-Matching.
- Gruppen-Edit mit sicherem Standard (Hinzufügen) und ausdrücklichem, gewarntem und
  bestätigtem Ersetzen.
- Keine Änderung an EPUB-Dateien, DB-Schema, Import oder Backup-Format.

**Non-Goals:**

- Keine freie Suche/Ersetzen über Namensteile, keine Transkriptions-/Tippfehler-
  Erkennung (z. B. Müller ↔ Mueller), kein gleichzeitiges Mergen aller Varianten.
- Keine Umbenennung in EPUB-Metadaten, keine Schema-Migration.
- Keine neuen Tastenkürzel oder Shortcut-Hilfe-Einträge.
- Keine Änderung der detail-Dialog-Semantik außer der gemeinsamen Helfer-Nutzung.

## Decisions

### 1. Gemeinsames Modul `epuby/core/authors.py`

Enthält die reine Logik, unabhängig von Flet und SQLite:

- `parse_authors(text)` / `format_authors(authors)`: Semikolon-Trennung, Komma bleibt
  im Namen; `detail.py` importiert und re-exportiert beide Namen, damit bestehende
  Importpfade (`from epuby.ui.views.detail import parse_authors`) erhalten bleiben.
- `author_signature(name)`: Vergleichsschlüssel für Varianten.
  1. Text trimmen, Leerraum normalisieren; NFKC/NFKD + Entfernen kombinierender
     Zeichen, casefold.
  2. Genau ein Komma mit nichtleeren Seiten: als „Nachname, Vorname“ behandeln und
     für die Signatur die Tokens der rechten Seite vor die der linken stellen
     („Fanu, Sheridan le“ → `("sheridan", "le", "fanu")`).
  3. Ohne (oder mit mehreren) Kommas: Tokens in Reihenfolge; Nicht-Alphanumerisches
     wird zu Leerzeichen, leere Tokens entfallen.
  - Dadurch matchen „Han Kang“/„Kang, Han“, „HAN KANG“, „J.R.R. Tolkien“/„J. R. R.
    Tolkien“; „Kang Han“ bleibt bewusst verschieden (Reihenfolge wird nur durch die
    Komma-Notation gedreht, nicht beliebig sortiert).
- `convert_author_name(name)`: erzeugt die jeweils andere Form oder `""`.
  - Genau ein Komma: `rechts + " " + links` („Kang, Han“ → „Han Kang“).
  - Kein Komma und mindestens zwei Wörter: letztes Wort = Nachname, davor = Vorname(n)
    („Sheridan le Fanu“ → „Fanu, Sheridan le“).
  - Ein einzelnes Wort oder mehrere Kommas: keine automatische Umwandlung.
- `author_name_options(name, known_names)`: Vereinigung aus erkannten Bestandsvarianten
  (gleiche Signatur, exakter Rohwert verschieden) und `convert_author_name(name)`,
  ohne den bisherigen Namen, dedupliziert, case-insensitiv alphabetisch sortiert.
- Listenhelfer: `replace_author(authors, old, new)` (nur exakte Treffer ersetzen,
  Ziel nur einmal behalten, Reihenfolge erhalten), `append_authors(authors, new)`
  (nur fehlende Namen anhängen, keine Dubletten), `updated_author_sort(old_authors,
  old_sort, new_authors)` (bei geändertem erstem Namen neuen ersten Namen setzen,
  sonst bestehenden Sortiernamen erhalten; leerer erster Name → `""`).

*Alternativen:* Heuristik direkt in der View wäre schwer testbar; Levenshtein/Fuzzy-
Matching würde zu viele falsche Zusammenführungen riskieren. Die Signatur-Regel ist
erklärbar, deterministisch und im Dialog durch Vorschau/Bestätigung abgesichert.

### 2. Repository: atomare Umbenennung

`Repository.rename_author(old: str, new: str) -> int`:

- Leere Namen oder `old == new` → 0, keine Schreiboperation.
- Betroffene Bücher per `json_each(authors)` mit `value = old` exakt bestimmen.
- Innerhalb **einer** Transaktion (`with self.conn:`) je Buch die neue Autorenliste
  über `replace_author` berechnen, `author_sort` über `updated_author_sort` pflegen
  und `UPDATE books SET authors = ?, author_sort = ?, updated_at = datetime('now')
  WHERE id = ?` ausführen. Die bestehenden `books_au`-Trigger aktualisieren FTS pro
  Zeile; der Commit erfolgt einmal am Ende, bei Fehler rollt SQLite alles zurück.
- Rückgabe: Anzahl geänderter Bücher. `Library.rename_author(old, new)` delegiert nur.

*Warum nicht `update_book` in Schleife:* Das committet pro Buch und wäre nicht atomar.
*Warum Signatur nicht in SQL:* SQLite hat keine passende Unicode-Normalisierung; die
betroffenen Zeilen werden ohnehin in Python gelesen, um Dubletten und `author_sort`
korrekt zu berechnen. Bei der erwarteten Bibliotheksgröße ist das unkritisch.

### 3. Gruppen-Edit: erweitertes `save_edits_many`

Signatur:
`Library.save_edits_many(ids, series=None, tags=None, authors=None, replace_authors=False) -> int`

- Nur nichtleere Felder wirken: Serie getrimmt, Tags bereinigte Liste, Autor:innen
  nichtleere Liste (Semikolon-Parsing erledigt die UI mit `parse_authors`).
- Autor:innen: `replace_authors=False` (Default) hängt fehlende Namen mit
  `append_authors` an; `replace_authors=True` ersetzt die Liste durch die eingegebene,
  dedupliziert in Eingabereihenfolge. Leere Liste/`None` ändert Autor:innen nie – auch
  nicht mit gesetzter Ersetzen-Option.
- Pro Buch werden die tatsächlich neuen Felder mit dem Ist-Stand verglichen; nur bei
  Abweichung wird `repo.update_book` aufgerufen. Rückgabe ist die Zahl tatsächlich
  geänderter Bücher (dadurch meldet „nur bereits vorhandene Namen hinzufügen“ 0 und
  „Keine Änderung“ statt einer falschen Erfolgsmeldung). Bei Autorenänderung wird
  `author_sort` mit `updated_author_sort` gepflegt; Serie/Tags-Verhalten bleibt wie
  bisher, die bisherigen Testfälle setzen neue Werte und bleiben grün.
- FTS und Filter profitieren von den vorhandenen Triggern und dem anschließenden
  `refresh_filters`/`refresh` der View.

### 4. UI: Metadaten-Dialog mit Autor:innen

`LibraryView._edit_books()` und Kontextmenü:

- Menüeintrag und Dialogtitel werden zu „Metadaten bearbeiten …“ bzw.
  „Metadaten bearbeiten (N ausgewählt)“ (Todo 30 nennt die Gruppe so).
- Felderreihenfolge bleibt Serie, Tags, danach neu „Autor:innen, mit Semikolon
  getrennt (leer = unverändert)“; Vorbefüllung nur bei über alle Bücher identischem
  Wert (Serie/Tags wie bisher, Autor:innen via `format_authors`).
- Checkbox „Bestehende Autor:innen ersetzen“ (Default aus). Bei Aktivierung erscheint
  eine rote Warnung („Achtung: Ersetzt die bisherigen Autor:innen aller ausgewählten
  Bücher.“). Ist das Autorenfeld nicht leer und die Option gesetzt, öffnet
  „Übernehmen“ zuerst eine Bestätigung („Autor:innen ersetzen?“ mit Anzahl und neuen
  Namen); Abbrechen schließt nur die Rückfrage, Bestätigen schließt beide Dialoge und
  ruft `save_edits_many(..., replace_authors=True)`. Ohne Option bzw. bei leerem Feld
  wird direkt gespeichert.
- Nach dem Speichern: `refresh_filters()`, `refresh()`, Snack mit geänderter Anzahl
  bzw. „Keine Änderung“.

### 5. UI: Umbenennen-Dialog und Einstieg

- Toolbar (`LibraryView._build`): `IconButton(Icons.MANAGE_ACCOUNTS, tooltip=
  "Autor:innen-Namen vereinheitlichen …")` rechts neben der Sortierung, Handler
  `_open_author_rename`.
- Neues Modul `epuby/ui/components/author_rename.py` mit
  `open_author_rename_dialog(ctx, on_renamed=None)`:
  - `repo.authors()` leer → `ctx.snack("Keine Autor:innen in der Bibliothek")`, kein
    Dialog.
  - Dialog „Autor:innen-Namen vereinheitlichen“: Dropdown „Bisheriger Name“ (alle
    Namen alphabetisch, kein Vorwert), Dropdown „Zielname / Variante“ (erst nach
    Quellwahl aktiv, Optionen aus `author_name_options`), Vorschauzeile und scrollbare
    Titelliste. Bei fehlenden Zieloptionen Hinweistext und deaktivierter Ziel-Dropdown.
  - Vorschau: `lib.books(author=old)` liefert die exakten Treffer; Anzeige von Anzahl,
    Titel und Autor:innenliste (sekundär klein). Wechsel des Zielnamens lässt die
    Vorschau unverändert.
  - „Umbenennen“ ist deaktiviert, solange kein gültiges, vom Quellnamen verschiedenes
    Ziel gewählt ist. Klick öffnet eine Bestätigung mit „N Buch/Bücher: „Alt“ → „Neu““
    plus Hinweis „nur Datenbank, EPUBs bleiben unverändert“. Abbrechen poppt nur die
    Bestätigung; Bestätigen ruft `lib.rename_author(old, new)`.
  - Erfolg: beide Dialoge schließen, Snack „N Bücher umbenannt: „Alt“ → „Neu““,
    Callback `on_renamed(old, new, count)` der View setzt `state["author"]` auf `new`,
    falls er `old` war, und refresht Filter/Liste. Fehler: Bestätigung schließen,
    Fehler snacken, Umbenennen-Dialog bleibt offen; DB-Rollback übernimmt das
    Repository.
  - Headless-Tests setzen die Kontrollen direkt und rufen `on_select`/Button-Handler;
    Updates an Controls nur bei `parent is not None` (wie `_update` in `library.py`).
  - Keine Kürzel: Offene Dialoge blockieren die Bibliotheks-Shortcuts bereits über
    `is_dialog_open`.

### 6. Tests und Doku

- `tests/test_authors.py`: Signatur/Varianten (Komma, Groß-/Kleinschreibung,
  Satzzeichen, Akzente, Reihenfolge), Umwandlung (mehrteilig, Komma, Einzelwort),
  Options-Dedupe/Sortierung, Listenhelfer, `author_sort`-Regel.
- `tests/test_epuby.py`: Repository-Umbenennung (mehrere Bücher, Dubletten, exakte
  Treffer, FTS neu/alt, `author_counts`, Rollback per fehlerauslösendem Trigger),
  `Library.rename_author` inkl. unveränderter EPUB-Hash; `save_edits_many` mit
  Hinzufügen/Ersetzen/leer/Idempotenz/`author_sort`/Rückgabezahl.
- `tests/test_ui_smoke.py`: Toolbar-Einstieg, leerer Bestand, Quell-/Zielauswahl,
  Vorschau, deaktivierte Aktion, Bestätigung/Abbruch, Erfolg mit Filterfolge und
  Fehlerpfad; Gruppen-Edit-Felder, Vorbefüllung, Hinzufügen, Dubletten, Ersetzen-
  Warnung/Rückfrage/Abbruch, leeres Feld, Sortiername/FTS, neuer Menüeintrag.
- `README.md`: Verwaltungsbeschreibung um Autor:innen-Vereinheitlichung und
  Gruppen-Edit-Hinzufügen/Ersetzen ergänzen. `todos.md` 29/30 abhaken mit
  Kurzsummary, Phasenkopf/Reihenfolge aktualisieren. `KONZEPT.md` §9, §11 und
  „Offene Datenqualität-Punkte“ auf erledigt setzen.

## Risks / Trade-offs

- **Heuristik erkennt nicht alle Varianten** (Transkription, Initialen, Mittelnamen,
  Suffixe) → bewusst kein Fuzzy-Matching; Nutzer kann vorhandene Varianten wählen und
  die Umwandlung deckt die beiden Standardformen ab; Vorschau zeigt exakt die Quelle.
- **Akzent-/Satzzeichen-Normalisierung kann seltene Namensgleichheiten gruppieren** →
  nur als Vorschlag, Umbenennung betrifft ausschließlich den exakt gewählten
  Quellnamen und erfordert Bestätigung.
- **`author_sort` bei erstem Namen verlorenem `file-as`** → Regel entspricht dem
  bestehenden Detail-Speichern (erster Name); bei unverändertem ersten Namen bleibt
  ein vorhandener Sortiername erhalten.
- **Gruppen-Ersetzen entfernt mehrere Autor:innen** → Standard ist Hinzufügen;
  Ersetzen braucht Option, Warnung und zusätzliche Rückfrage; leeres Feld ist No-op.
- **SQLite-Transaktion + FTS-Trigger** → eine Transaktion; Rollback-Test mit
  fehlerauslösendem Trigger sichert Atomarität ab.
- **Headless-Flet-Tests** → Stub-Page und direkte Control-Inspektion; `.update()` nur
  bei eingehängtem Control, damit Tests ohne Page-Baum stabil bleiben.
- **Geänderte Rückgabezahl von `save_edits_many`** → präzisere Snack-Meldungen; alle
  bisherigen Tests setzen tatsächlich neue Werte und bleiben unverändert gültig.

## Migration Plan

Keine Schema- oder Datenmigration. Rollback = Revert des Changes; Umbenennungen in der
DB sind irreversible Datenänderungen, daher Vorschau und Bestätigung. Backups enthalten
die DB automatisch; EPUB-Dateien bleiben byte-identisch.
