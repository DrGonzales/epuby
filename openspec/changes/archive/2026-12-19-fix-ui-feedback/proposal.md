# Proposal

## Why

Vier Rückmeldungen aus `todo_2.md` (Todos 33–36) betreffen die tägliche
Bedienung der App: Ein Rechtsklick während einer Mehrfachauswahl verändert die
Auswahl und öffnet das Kontextmenü bzw. den Metadaten-Dialog nicht zuverlässig;
der Reader startet beim ersten Öffnen fest im hellen Schema statt im Theme der
Verwaltung; offene Dialoge lassen sich nicht mit `Esc` verlassen; und die
Fenstergröße wird beim Beenden nicht gemerkt. Die vier Punkte sind als Phase H
vorgeschaltet, bevor die größeren Ausbau-Todos (31 Sammlungen, 32
Seitenblättern) beginnen.

## What Changes

- **Rechtsklick bei Mehrfachauswahl (Todo 33):** Primärklick und Rechtsklick
  werden getrennt. Ein Rechtsklick auf Kachel/Zeile verändert die aktive
  Auswahl nicht mehr; das Kontextmenü öffnet zuverlässig, und seine Aktionen
  nutzen weiterhin die Scope-Regel (angeklicktes Buch gehört zur Auswahl →
  Aktion für die gesamte Auswahl, sonst für das Einzelbuch). Auswahländerungen
  aktualisieren die betroffenen Kacheln/Zeilen gezielt statt die gesamte
  Bibliothek neu aufzubauen.
- **Reader-Start im Theme der Verwaltung (Todo 34):** Solange kein
  Leseschema gespeichert ist (`reader.scheme`), übernimmt der Reader beim
  ersten Öffnen das aktuelle App-Theme der Verwaltung (Dunkel → Leseschema
  `dunkel`, Hell → `hell`) statt fest auf `hell` zu starten. Sobald der Nutzer
  ein Leseschema wählt, gilt dieses gespeichert fort; ein Wechsel des
  Leseschemas lässt das App-Theme unverändert.
- **Dialoge mit `Esc` schließen (Todo 35):** `Esc` schließt den obersten offenen
  modalen Dialog (auch verschachtelte Bestätigungen) auf demselben Weg wie
  „Abbrechen“/„Schließen“, ohne Änderungen zu übernehmen. Darunterliegende
  Dialoge bleiben offen; die Tastenkürzel-Hilfe nennt `Esc`. Snackbars zählen
  nicht als Dialog, und der Import-Fortschrittsdialog bleibt als laufende
  Operation von `Esc` ausgenommen.
- **Fenstergröße merken (Todo 36):** Die zuletzt eingestellte Breite und Höhe
  des App-Fensters wird in den DB-Einstellungen gespeichert und beim nächsten
  Start vor dem ersten Anzeigen wieder angewendet; Werte werden auf die
  Mindestgröße (960×620) begrenzt. Minimiert-, Vollbild- und Zen-Zustände
  werden nicht als Zielgröße übernommen.

**Out of scope:** Sammlungen (31), Seitenblättern im Reader (32),
Datenleichen/Wartung (25), neue Kontextmenü-Aktionen, neue Leseschemata,
Änderungen an EPUB-Dateien, Speichern von Fensterposition oder
Maximiert-/Vollbildzustand, Persistenz des Verwaltungs-Themes sowie eine
Schema-Migration.

## Capabilities

### New Capabilities

- `window-state`: Persistente Fenstergröße der Desktop-App mit Begrenzung,
  Laden vor dem ersten Anzeigen und Rückfall auf Defaults.

### Modified Capabilities

- `ui-library`: Rechtsklick in der Mehrfachauswahl verändert die Auswahl nicht
  und öffnet Kontextmenü/Metadaten-Dialog zuverlässig; gezielte
  Auswahlaktualisierung.
- `reader`: Erststart ohne gespeichertes Leseschema übernimmt das App-Theme
  der Verwaltung; gespeicherte Schema-Wahl hat Vorrang.
- `keyboard-shortcuts`: `Esc` schließt den obersten modalen Dialog
  (ausgenommen Import-Fortschritt) und die Hilfe dokumentiert das Kürzel.

## Impact

- `epuby/ui/components/books.py` und `context_menu.py`:
  Primär-/Sekundärtap-Trennung, Menü-Wrapper.
- `epuby/ui/views/library.py`: Auswahl-Toggle mit gezielten Updates,
  Import-Fortschrittsdialog als nicht per `Esc` schließbar markiert.
- `epuby/ui/shortcuts.py`: gemeinsamer `Esc`-Dialog-Helfer und aktualisierte
  Keymaps/Hilfe; `epuby/ui/components/shortcuts.py` zeigt `Esc` an.
- `epuby/ui/views/reader.py`: Start-Schema aus App-Theme bei fehlendem
  `reader.scheme`; `epuby/ui/views/detail.py`: `Esc`-Schließen mit
  Wiederherstellung des Keyboard-Handlers; `epuby/ui/app.py`: `Esc` im
  Bibliotheks-Handler, Fenstergröße laden/speichern.
- Neues framework-freies Modul `epuby/core/window.py` für Laden/Speichern/
  Begrenzen der Fenstergröße (nutzt die `settings`-Tabelle über
  `Repository.get_setting`/`set_setting`); `epuby/ui/app.py` bindet Flet-
  Fensterevents und wendet die Größe beim Start an.
- Tests: Erweiterungen in `tests/test_ui_smoke.py` und
  `tests/test_shortcuts.py` sowie neue Tests für Fenstergröße (z. B.
  `tests/test_window_state.py`).
- Dokumentation: `todos.md` (33–36 abhaken), `KONZEPT.md` (Stand/Entscheidungen),
  ggf. `README.md` (Bedienhinweise zu `Esc`, Reader-Start-Theme, Fenstergröße).
- Keine neuen Abhängigkeiten, keine Änderung an DB-Schema, Import, Export oder
  Backup-Format.
