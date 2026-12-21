# Tasks

## 1. Reine Auswahl- und Gestenlogik

- [x] 1.1 `epuby/ui/selection.py` anlegen: `ModifierState` (Key-Down/Key-Up,
  Ctrl/Shift-Abfrage, `reset`), Auswahl-/Anker-Helfer (Einfachklick, Strg-Toggle,
  Shift-Bereich über sichtbare ID-Reihenfolge inkl. Fallback ohne sichtbaren
  Anker) und Doppelklick-Entscheidung mit injizierbarer Uhr/Schwelle (400 ms).
  Verifiziert durch Import-Smoke und die Tests aus 1.2.
- [x] 1.2 `tests/test_selection.py` ergänzen: Einfachklick ersetzt Auswahl und
  setzt Anker; Strg-Toggle inkl. Entfernen setzt Anker; Shift-Bereich
  einschließlich, Anker bleibt; fehlender/ausgeblendeter Anker ergibt nur das
  angeklickte Buch; schnelle Klicks auf verschiedene Bücher und Klicks mit
  Modifier sind kein Doppelklick; Zeitfenster-Grenze und Reset des
  Doppelklick-Zustands. Verifiziert mit
  `.venv/bin/python -m unittest discover -s tests`.
- [x] 1.3 Tests, Lint und Commit: `.venv/bin/python -m unittest discover -s
  tests` sowie `.venv/bin/ruff check .` und `.venv/bin/ruff format --check .`
  müssen mit Exit-Code 0 laufen; danach Conventional Commit
  `feat(ui): Auswahlgesten und Ankerlogik kapseln`.

## 2. Oberfläche ohne Auswahl-Modus und mit Umrandung

- [x] 2.1 `epuby/ui/components/books.py` und
  `epuby/ui/components/context_menu.py` umstellen: `Checkbox`, `checkbox_host`,
  `select_mode`, `set_select_mode` entfernen; `BookItem.set_selected` setzt nur
  die `Card.shape`/`ListTile.shape` (gleicher Radius, ausgewählte Umrandung in
  Seed-Farbe, sonst transparent/0) und liefert Änderungshinweis; die
  Primärgeste delegiert an die View, Sekundärtap öffnet weiterhin nur das Menü.
  Verifiziert mit Smoke-Tests für fehlende Checkboxen, Umrandung bei
  Auswahl/Abwahl, Control-Identität und auswahlneutralen Rechtsklick.
- [x] 2.2 `epuby/ui/views/library.py` und `epuby/ui/app.py` umstellen:
  `select_mode`, `toggle_select_mode`, `select_btn`, `_select_all_in_mode`,
  `_escape_selection` und AppBar-`select_btn` entfernen; `state` um
  `anchor_id` erweitern; Toolbar bleibt immer sichtbar,
  `selection_bar.visible = bool(selected)` und Aktualisierung von Anzahl/Buttons
  über `_refresh_selection_bar`; `select_all_visible`/`clear_selection` liefern
  gezielte Control-Patches für betroffene Handles und die Leiste; `refresh()`
  pruned Auswahl und Anker. Verifiziert mit angepassten Smoke-Tests für
  Leiste unter Toolbar, verschwindende Leiste bei leerer Auswahl, Erhalt über
  Filter/Ansicht und unveränderte übrige Controls/keine Neusortierung.
- [x] 2.3 Tastenkürzel auf die neue Auswahl umstellen:
  `epuby/ui/shortcuts.py` `LIBRARY_SHORTCUTS` ohne `Strg+Shift+A` mit direktem
  `Strg+A`/`Esc`; `LibraryView.on_keyboard` entfernt den
  `Strg+Shift+A`-Zweig, `Strg+A` ruft `select_all_visible()` direkt auf, `Esc`
  leert die Auswahl; Suchfokus-/Dialog-Guard bleibt davor erhalten.
  `tests/test_shortcuts.py` und die Hilfe-Tests in `tests/test_ui_smoke.py`
  prüfen: `Strg+Shift+A` wirkungslos, `Strg+A` wählt sichtbare Bücher ohne
  Modus, `Esc` leert Auswahl, Hilfe nennt `Strg+A`/`Esc` und kein
  `Strg+Shift+A`. Verifiziert mit Unit-Tests.
- [x] 2.4 Tests, Lint und Commit: `.venv/bin/python -m unittest discover -s
  tests` sowie `.venv/bin/ruff check .` und `.venv/bin/ruff format --check .`
  müssen mit Exit-Code 0 laufen; danach Conventional Commit
  `feat(ui): Auswahl-Modus durch Umrandung und Leiste ersetzen`.

## 3. Mausgesten, Modifier-Tracker und Doppelklick

- [x] 3.1 `epuby/ui/components/modifiers.py` anlegen und in der
  Bibliotheksansicht (Stack, 1×1-Begleiter mit `ft.KeyboardListener`,
  `autofocus=True`) einbinden, ohne Kacheln/Listen/Reader zu wrappen. Key-Down/
  Key-Up der Modifier in `ModifierState` pflegen, Page-Key-Down-Flags
  synchronisieren, Reset bei Suchfokus, Dialog, Ansichtswechsel (Reader/Detail)
  und Wiederanzeige der Bibliothek; Fokus nach Suchblur/Rückkehr per
  `page.run_task` wiederherstellen. Verifiziert durch Headless-Tests der
  Event-Handler/Reset-Logik und Smoke-Test des Mountens.
- [x] 3.2 `epuby/ui/views/library.py` Gesten integrieren: `_handle_primary`
  löst über `selection.py` Einfachklick (nur dieses Buch + Anker),
  `Strg+Klick` (Toggle + Anker), `Shift+Klick` (Bereich ab sichtbarem Anker in
  aktueller `_shown_books()`-Reihenfolge, sonst Einzelbuch) und Doppelklick
  (zweimal gleiches Buch innerhalb 400 ms ohne Modifier öffnet
  `on_open_detail` ohne erneute Auswahländerung) auf; injizierbare Uhr für
  Tests; gezielte Shape-/Leisten-Patches, keine Komplett-Rebuilds; Anker-Pruning
  bei Refresh/Löschen. Kontextmenü-Scope-Regel bleibt dynamisch und unverändert.
  Verifiziert mit `tests/test_ui_smoke.py`-Tests für Einfach-/Strg-/Shift-Klick,
  Bereichsreihenfolge mit Filter/Sortierung, fehlenden Anker, Doppelklick mit
  Fake-Uhr, schnelle Klicks auf verschiedene Bücher, Modifier verhindert
  Doppelklick, Rechtsklick ohne Auswahländerung sowie unveränderte Controls bei
  gezielten Updates.
- [x] 3.3 Tests, Lint und Commit: `.venv/bin/python -m unittest discover -s
  tests` sowie `.venv/bin/ruff check .` und `.venv/bin/ruff format --check .`
  müssen mit Exit-Code 0 laufen; danach Conventional Commit
  `feat(ui): Strg-/Shift-Klick und Doppelklick öffnen Detail-Editor`.

## 4. Dokumentation und GUI-Prüfpunkte

- [ ] 4.1 `README.md` aktualisieren: Beschreibung der Mehrfachauswahl
  (Umrandung, Strg/Shift-Klick, Doppelklick, Leiste unter stets sichtbarer
  Toolbar, kein Auswahl-Modus/keine Checkboxen), Kürzeltabelle ohne
  `Strg+Shift+A` mit direktem `Strg+A`/`Esc` und manuelle GUI-Checkliste
  (Einfachklick wählt nur dieses Buch; Strg+Shift-Bereich; Doppelklick öffnet
  Detail-Editor ohne Klickverzögerung; Rechtsklick ändert Auswahl nicht;
  Leiste unter Toolbar; Auswahl überlebt Suche/Filter/Ansicht; Umrandung ohne
  Layoutsprung/Flackern; Fokus-/Dialogwechsel setzt Modifier zurück).
  Verifiziert durch Diff-Prüfung.
- [ ] 4.2 `KONZEPT.md` um Entscheidung/Stand ergänzen (Modus-/Checkbox-Entfall,
  Umrandung, Gesten, Modifier-Begleiter und Flet-1.1.4-Befund, Doppelklick ohne
  `on_double_tap`) und `todos.md` den Punkt **37 · Mehrfachauswahl überarbeiten**
  in Phase H mit Umsetzungsvermerk abhaken; `todo_2.md` bleibt unverändert
  (Diff-/Status-Prüfung).
- [ ] 4.3 Tests, Lint und Commit: `.venv/bin/python -m unittest discover -s
  tests` sowie `.venv/bin/ruff check .` und `.venv/bin/ruff format --check .`
  müssen mit Exit-Code 0 laufen; danach Conventional Commit
  `docs(ui): Mehrfachauswahl und Tastenkürzel dokumentieren`.

## Workflow follow-up

- GUI-Sichtprüfung mit `epuby` anhand der README-Checkliste durchführen
  (insbesondere Umrandung ohne Layoutsprung, sofortiger Einzelklick,
  Doppelklick-Verhalten, Strg/Shift inkl. Loslassen/Fokuswechsel, Leiste unter
  Toolbar, Rechtsklick ohne Auswahländerung).
- Nach Review `openspec validate rework-multi-selection --strict` ausführen und
  den Change archivieren; die Deltas in `ui-library` und `keyboard-shortcuts`
  mergen und prüfen, dass `todo_2.md` unverändert bleibt.
