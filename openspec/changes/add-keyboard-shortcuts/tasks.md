# Tasks

## 1. Matching, Keymaps und Kontextschutz

- [ ] 1.1 `epuby/ui/shortcuts.py` anlegen: `normalize_key`, `event_combo`,
  `matches` (exakte Modifier, Aliase für Esc/Pfeile/Plus/Minus),
  `active_dialog(page)`/`is_dialog_open(page)` (nur `ft.AlertDialog`,
  Stub-Fallback `page.dialogs`), Keymap-Konstanten
  `LIBRARY_SHORTCUTS`/`READER_SHORTCUTS` (Combo + deutsche Beschreibung).
  Verifikation: Import-Smoke.
- [ ] 1.2 `tests/test_shortcuts.py`: Normalisierung/Aliase, exakte Modifier,
  `Strg+Plus` mit/ohne Shift, Dialog-Guard (AlertDialog blockiert, SnackBar
  nicht, oberster Dialog), Keymap-Abdeckung. Verifikation: neue Tests grün.
- [ ] 1.3 Tests + ruff laufen lassen, dann Commit, z. B.
  `feat(ui): Tastenkürzel-Matching und Kontextschutz`.

## 2. Hilfe-Dialog und AppBar-Einstieg

- [ ] 2.1 `epuby/ui/components/shortcuts.py`: `build_shortcuts_dialog(page)` mit
  Abschnitten Bibliothek/Reader aus den Keymap-Konstanten, „Schließen“-Button.
  Verifikation: Import-Smoke.
- [ ] 2.2 `epuby/ui/app.py`: Tastatur-`IconButton` (Tooltip „Tastenkürzel (F1)“)
  in der AppBar, öffnet den Dialog; Bibliotheks-Handler setzt `F1`/Hilfe.
  Verifikation: bestehende UI-Smoke-Tests grün.
- [ ] 2.3 UI-Smoke-Tests: Dialog-Aufbau über Stub-Page (Titel, Abschnitte,
  Schließen) und F1 öffnet den Dialog. Verifikation: Tests grün.
- [ ] 2.4 Tests + ruff laufen lassen, dann Commit, z. B.
  `feat(ui): Hilfe-Dialog für Tastenkürzel`.

## 3. Bibliothek und Verwaltung

- [ ] 3.1 `epuby/ui/views/library.py`: Fokus-Tracking für die Suche
  (`on_focus`/`on_blur`), Handler für `Strg+F`, `Strg+I`, `Strg+Shift+A`,
  `Strg+A` (Auswahlmodus an), `Esc` (Modus verlassen/Auswahl leeren),
  `Strg+E`, `Entf`/`Backspace`, `Enter` (genau ein Buch), `Strg+Shift+L`;
  Guards für offenen Dialog, Suchfokus und leere Auswahl; Tooltips um Kürzel
  ergänzen (Import, Ansicht, Auswahl, Export, Löschen).
  Verifikation: Handler-Tests mit Fake-Events/Stubs.
- [ ] 3.2 `tests/test_ui_smoke.py`: Tests für Suche-Fokus, Auswahl per
  `Strg+A`/`Esc`, Export-/Lösch-Callbacks, Detail bei genau einem Buch,
  Ansichtswechsel, Guards (Dialog/Suchfokus/leere Auswahl).
  Verifikation: Tests grün.
- [ ] 3.3 Tests + ruff laufen lassen, dann Commit, z. B.
  `feat(ui): Tastenkürzel für Bibliothek und Verwaltung`.

## 4. Detail-Dialog: Strg+S

- [ ] 4.1 `epuby/ui/views/detail.py`: eigener Keyboard-Handler nur für den
  Detail-Dialog (`active_dialog(page) is dlg`), `Strg+S` ruft denselben
  Speichern-Pfad; vorherigen Handler merken und bei Speichern/Zurück/Lesen/
  Löschen/`on_dismiss` idempotent wiederherstellen; „Speichern“-Tooltip
  „(Strg+S)“. Verifikation: Handler-Tests.
- [ ] 4.2 UI-Smoke-Tests: `Strg+S` speichert und schließt, Guard bei offener
  Lösch-Rückfrage, `Strg+S` ohne Detail-Dialog folgenlos,
  Handler-Wiederherstellung nach Schließen. Verifikation: Tests grün.
- [ ] 4.3 Tests + ruff laufen lassen, dann Commit, z. B.
  `feat(ui): Strg+S speichert im Detail-Dialog`.

## 5. Reader

- [ ] 5.1 `epuby/ui/views/reader.py`: Helfer `_set_scheme`,
  `_change_width_by`, `_nudge_temperature`, `_toggle_zen`; `_on_keyboard`
  erweitern um `Alt+Links/Rechts`, `F11`/`Esc`, `Strg+Plus/Minus`,
  `Strg+Links/Rechts`, `Strg+1/2/3`, `Alt+Hoch/Runter`, `F1`; Dialog-Guard;
  Werte persistieren; Tooltips um Kürzel ergänzen; Seite bleibt bei nativem
  Scrollen.
- [ ] 5.2 UI-Smoke-Tests: Kapitelwechsel, Grenzen (erstes/letztes Kapitel),
  Zen per F11/Esc, Schrift, Breite (Klemmen + Speichern), Schema (Speichern),
  Temperatur (Klemmen + Speichern), F1, Dialog-Guard, natives Scrollen nicht
  abgefangen (PageDown/Leertaste lösen keinen Kapitelwechsel aus).
- [ ] 5.3 Tests + ruff laufen lassen, dann Commit, z. B.
  `feat(reader): Tastenkürzel für Kapitel, Zen und Lesedesign`.

## 6. Dokumentation und Abschluss

- [ ] 6.1 README: Abschnitt „Tastenkürzel“ (Tabelle Bibliothek/Detail/Reader,
  Hinweis auf F1), manuellen GUI-Prüfpunkt für Tastenkürzel ergänzen;
  `todos.md` 28 auf `[x]` mit Zusammenfassung; `KONZEPT.md`
  §9/Struktur/Testzahl aktualisieren.
- [ ] 6.2 Gesamtlauf `.venv/bin/python -m unittest discover -s tests` + ruff;
  danach Commit, z. B. `docs: Todo 28 abgeschlossen - Tastenkürzel`.
