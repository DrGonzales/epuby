# Tasks

## 1. Todo 33 – Rechtsklick und gezielte Auswahlupdates

- [x] 1.1 `epuby/ui/components/books.py` und `context_menu.py` auf getrennte
  Primär-/Sekundärtaps umstellen: Karten/Zeilen liefern Inhalt plus Handle
  (`Control` + `set_selected`), der Kontextmenü-Wrapper öffnet das Menü nur über
  den Sekundärtap an der Zeigerposition (`secondary_trigger=None`, `open` per
  `page.run_task`), Checkbox und Zeilen-Buttons behalten eigene Handler.
  Verifiziert mit Smoke-Tests, die Primärtap, Sekundärtap und Button-Klick
  getrennt prüfen.
- [x] 1.2 `epuby/ui/views/library.py` auf dynamische Menü-Scopes und gezielte
  Updates umstellen: Menüaktionen lösen `state["selected"]` erst beim Klick auf,
  `_toggle_selection`/`select_all_visible`/`clear_selection` aktualisieren nur
  betroffene Handles und die Auswahl-Leiste, `refresh()` pflegt die Handle-Map.
  Verifiziert mit Tests für Rechtsklick ohne Auswahländerung, Scope-Regel
  (ausgewählt/nicht ausgewählt/Einzelbuch), Metadaten-Dialog in der
  Mehrfachauswahl, unveränderte Control-Identität der übrigen Kacheln und
  Bereinigung gelöschter IDs.
- [x] 1.3 Dokumentation: `KONZEPT.md` um den Stand zu Rechtsklick/gezielten
  Auswahlupdates ergänzen, `todos.md` Todo 33 abhaken und den manuellen
  GUI-Prüfpunkt in `README.md` ergänzen. Verifiziert durch Diff-Prüfung der
  genannten Dateien.
- [x] 1.4 Tests, Lint und Commit: `.venv/bin/python -m unittest discover -s tests`
  sowie `.venv/bin/ruff check .` und `.venv/bin/ruff format --check .` müssen mit
  Exit-Code 0 durchlaufen; danach Conventional Commit
  `fix(ui): Rechtsklick bei Mehrfachauswahl stabilisieren`.

## 2. Todo 34 – Reader-Start im Theme der Verwaltung

- [x] 2.1 `epuby/ui/views/reader.py` anpassen: `_load_settings` nutzt ein
  gültiges gespeichertes `reader.scheme` mit Vorrang; fehlt es, ist es leer oder
  unbekannt, wird `page.theme_mode == ft.ThemeMode.DARK` auf `dunkel` und sonst
  auf `hell` abgebildet. Laden schreibt `reader.scheme` nicht; `_set_scheme`
  bleibt einzige Persistenz und ändert `page.theme_mode` nicht. Verifiziert mit
  `ReaderView`-Tests für dunkles/helles App-Theme, gespeichertes Schema
  (Sepia/Dunkel), fehlenden Schlüssel nach dem Öffnen und unverändertes
  App-Theme beim Schemawechsel.
- [x] 2.2 Dokumentation: Reader-Abschnitt in `KONZEPT.md` um das Start-Schema
  ergänzen, `todos.md` Todo 34 abhaken und `README.md` um den GUI-Prüfpunkt
  (Dunkel/Hell beim ersten Öffnen) erweitern. Verifiziert durch Diff-Prüfung der
  genannten Dateien.
- [x] 2.3 Tests, Lint und Commit: `.venv/bin/python -m unittest discover -s tests`
  sowie `.venv/bin/ruff check .` und `.venv/bin/ruff format --check .` müssen mit
  Exit-Code 0 durchlaufen; danach Conventional Commit
  `fix(reader): Startfarbschema aus App-Theme ableiten`.

## 3. Todo 35 – Dialoge mit Esc schließen

- [x] 3.1 `epuby/ui/shortcuts.py` um den zentralen Esc-Helfer erweitern:
  obersten offenen `AlertDialog` über `active_dialog` ermitteln, optionalen
  Schließen-Callback bzw. „Esc deaktiviert“-Marker in `dialog.data` auswerten,
  sonst `page.pop_dialog()`; `DIALOG_SHORTCUTS` mit `Esc` anlegen. Verifiziert in
  `tests/test_shortcuts.py` für obersten Dialog, Snackbar ignoriert, Standard-
  Pop, eigenen Callback und deaktivierten Import-Fortschritt.
- [x] 3.2 Dialog- und Handler-Integration: Detail-Dialog registriert sein
  vorhandenes `close` (Keyboard-Handler-Wiederherstellung + Pop), der
  Import-Fortschrittsdialog wird als nicht per `Esc` schließbar markiert;
  App-Bibliotheks-, `LibraryView`-, Detail- und Reader-Handler rufen den Helfer
  vor ihrem Dialog-Guard auf. Hilfe-Dialog zeigt den Abschnitt „Dialoge“ mit
  `Esc`. Verifiziert mit `tests/test_ui_smoke.py`-Tests für Bibliothek, Detail +
  Lösch-Rückfrage (nur oberster schließt, danach Bibliothekskürzel wieder aktiv),
  Reader mit Dialog (Zen bleibt), About/Shortcuts, Autor:innen-Dialog,
  Import-Ergebnis, Import-Fortschritt bleibt offen und Snackbar blockiert `Esc`
  im Auswahlmodus nicht.
- [x] 3.3 Dokumentation: Tastenkürzel-Abschnitt in `KONZEPT.md` und `README.md`
  um `Esc` für Dialoge ergänzen, `todos.md` Todo 35 abhaken und die
  GUI-Prüfpunkte notieren. Verifiziert durch Diff-Prüfung der genannten Dateien.
- [x] 3.4 Tests, Lint und Commit: `.venv/bin/python -m unittest discover -s tests`
  sowie `.venv/bin/ruff check .` und `.venv/bin/ruff format --check .` müssen mit
  Exit-Code 0 durchlaufen; danach Conventional Commit
  `feat(ui): Dialoge per Esc schließen`.

## 4. Todo 36 – Fenstergröße merken

- [x] 4.1 Neues framework-freies Modul `epuby/core/window.py`: Konstanten
  (`DEFAULT_WIDTH=1280`, `DEFAULT_HEIGHT=860`, `MIN_WIDTH=960`, `MIN_HEIGHT=620`),
  Laden/Speichern über `Repository.get_setting`/`set_setting` sowie Validierung
  (endliche positive Zahlen) und Begrenzung auf das Mindestmaß. Verifiziert in
  neuen Tests `tests/test_window_state.py`: fehlende, leere, nicht-numerische,
  nicht-positive und nicht-endliche Werte fallen auf 1280×860; 500×300 wird auf
  960×620 begrenzt; gültige Werte bleiben erhalten; Speichern/Laden-Roundtrip.
- [x] 4.2 `epuby/ui/app.py` anbinden: gespeicherte Größe vor dem ersten
  `page.add`/Update/Splash anwenden, `page.window.on_event` auf `RESIZED` und
  `CLOSE` registrieren, nur bei positiv-endlichen Maßen und ohne
  `full_screen`/`minimized`/`maximized` speichern (Zen über `full_screen`),
  Fehler loggen ohne Absturz, `prevent_close` nicht setzen. Verifiziert mit
  Headless-Tests für Startwerte und Event-Callbacks (gültige Größe speichert,
  Vollbild/minimiert/maximiert/Zen speichert nicht).
- [x] 4.3 Dokumentation: `KONZEPT.md` um Fenstergrößen-Persistenz ergänzen,
  `todos.md` Todo 36 abhaken und den manuellen GUI-Prüfpunkt (Größe ändern →
  beenden → neu starten; Mindestmaß) in `README.md` ergänzen. Verifiziert durch
  Diff-Prüfung der genannten Dateien.
- [x] 4.4 Tests, Lint und Commit: `.venv/bin/python -m unittest discover -s tests`
  sowie `.venv/bin/ruff check .` und `.venv/bin/ruff format --check .` müssen mit
  Exit-Code 0 durchlaufen; danach Conventional Commit
  `feat(ui): Fenstergröße persistieren`.

## 5. Integration und manuelle Prüfung

- [x] 5.1 Gesamtprüfung: `.venv/bin/python -m unittest discover -s tests`,
  `.venv/bin/ruff check .`, `.venv/bin/ruff format --check .` und
  `openspec validate fix-ui-feedback --strict` müssen erfolgreich sein; alle
  Aufgaben 1–4 sind abgehakt und die Änderungen sind in Gruppen-Commits
  festgehalten.
- [ ] 5.2 Manueller GUI-Prüfpunkt (headless nicht ausführbar): Rechtsklick in
  der Mehrfachauswahl ändert die Auswahl nicht und öffnet zuverlässig Menü bzw.
  Metadaten-Dialog; Reader startet bei fehlendem `reader.scheme` im jeweiligen
  App-Theme; `Esc` schließt oberste Dialoge inklusive verschachtelter Rückfragen
  und lässt den Import-Fortschritt aus; Fenstergröße bleibt nach Neustart
  erhalten. Verifiziert durch Abhaken nach Sichtprüfung durch den Nutzer.

## Workflow follow-up

- Nach Review und Freigabe der Planung den Change mit `/openspec-apply-change`
  implementieren; jede Task-Gruppe erst nach grünen Tests und sauberem Ruff-Lauf
  committen.
- Nach Abschluss `openspec validate fix-ui-feedback --strict` erneut ausführen und
  den Change archivieren; `todo_2.md` bleibt unverändert und unversioniert.
