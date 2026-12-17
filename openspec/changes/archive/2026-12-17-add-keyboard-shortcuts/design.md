# Design

## Context

Stand der Technik in der App:

- **Reader** (`epuby/ui/views/reader.py`): `page.on_keyboard_event` ist bereits
  gesetzt (`_on_keyboard`) und behandelt bisher nur `Esc` im Zen-Modus; beim
  Schließen wird der vorherige Handler wiederhergestellt (`_prev_keyboard`).
  Vorhandene Aktionen: Kapitel zurück/weiter + Kapitel-Dropdown, Zen (Button,
  `Esc`), Schrift ±2 px, Lesebreite 480–900 px in 20-px-Schritten, Farbschema
  Hell/Sepia/Dunkel, Temperatur −1…+1 (Slider, 0,1-Schritte), internes
  Scrollen, extern öffnen, zurück zur Bibliothek.
- **Bibliothek/Verwaltung** (`epuby/ui/views/library.py`, `app.py`): Suche,
  Autor-/Sprach-/Sortier-Dropdown, Import, Auswahl-Modus mit Auswahl-Leiste
  (Exportieren, Bearbeiten, Löschen, Alle sichtbaren, Aufheben), Detail öffnen,
  Raster/Liste, Backup/Restore, Theme, About, Sicherung.

### Inventur – Funktionen und Kürzel-Entscheidung

| Bereich | Funktion | Kürzel | Begründung |
|---|---|---|---|
| Global | Hilfe „Tastenkürzel“ | `F1` | OS-/Editor-Konvention für Hilfe |
| Bibliothek | Suche fokussieren | `Strg+F` | Browser-/Editor-Konvention „Find“ |
| Bibliothek | Importieren | `Strg+I` | Merkbild Import; kein Konflikt mit Textfeldern |
| Bibliothek | Auswahl-Modus umschalten | `Strg+Shift+A` | Erweitert `Strg+A`; unabhängig vom Suchfeld |
| Bibliothek | Alle sichtbaren auswählen | `Strg+A` | Dateimanager-/Listen-Konvention |
| Bibliothek | Auswahl aufheben / Modus verlassen | `Esc` | Dialog-/Auswahl-Konvention |
| Bibliothek | Auswahl exportieren | `Strg+E` | Export-Konvention |
| Bibliothek | Auswahl löschen | `Entf` / `Backspace` | Dateimanager-Konvention; Rückfrage bleibt |
| Bibliothek | Detail öffnen (genau 1 ausgewählt) | `Enter` | Öffnen-Konvention |
| Bibliothek | Raster/Liste umschalten | `Strg+Shift+L` | „Liste“-Merkbild, kollisionsfrei |
| Detail-Dialog | Metadaten speichern | `Strg+S` | Editor-/Browser-Konvention „Speichern“ |
| Reader | Vorheriges/nächstes Kapitel | `Alt+Links` / `Alt+Rechts` | Browser-Navigation zurück/vor |
| Reader | Zen ein/aus | `F11`; beenden `Esc` | Vollbild-Konvention; `Esc` bereits vorhanden |
| Reader | Schrift größer/kleiner | `Strg+Plus` / `Strg+Minus` | Zoom-Konvention |
| Reader | Lesebreite schmaler/breiter | `Strg+Links` / `Strg+Rechts` | Pfeile = Breite; 20 px, geklemmt |
| Reader | Farbschema | `Strg+1` Hell, `Strg+2` Sepia, `Strg+3` Dunkel | Direktwahl statt Durchschalten |
| Reader | Temperatur wärmer/kälter | `Alt+Hoch` / `Alt+Runter` | räumliche Richtung; 0,1-Schritte |
| Reader | Scrollen | nativ (`PageUp/Down`, `Leertaste`, `↑/↓`) | nicht abfangen, Verhalten bleibt |
| Beide | Filter-Dropdowns, Backup/Restore, Theme, About, extern öffnen | bewusst keins | kein Standard bzw. selten; vermeidet Konflikte/Überladung |

### Flet-1.1.4-Recherche

- `page.on_keyboard_event` liefert `KeyboardEvent(key, shift, ctrl, alt, meta)`;
  `key` ist ein lesbares Label wie `A`, `Escape`, `ArrowLeft`, `F1`. Das ist
  die einzige globale Tastatur-API in der installierten Version.
- Das Event wird **global** zugestellt: Es kommt auch an, wenn ein Textfeld,
  Dropdown oder ein anderes Control den Fokus hat, und wird vom Control nicht
  konsumiert (bekanntes Flet-Verhalten, Issue #6261). Deshalb sind Guards
  zwingend: sonst würde z. B. `Strg+A` im Suchfeld Bücher auswählen oder
  `Entf` beim Tippen die Auswahl löschen.
- `ft.KeyboardListener` existiert, braucht aber Fokus/Autofokus und liefert
  keine Modifier → für globale Shortcuts ungeeignet.
- `TextField` bietet `on_focus`/`on_blur`; `focus()` ist async (Aufruf über
  `page.run_task` mit Fallback für Stub-Pages). Ein `blur()` gibt es nicht –
  `Esc` im Suchfeld wird daher nicht abgefangen.
- Dialoge landen in `page._dialogs.controls` (private API, aber Flet-Version
  ist gepinnt). Snackbars werden ebenfalls über `show_dialog` gezeigt; der
  Guard prüft deshalb gezielt auf `ft.AlertDialog`, nicht auf „irgendein
  Dialog“. Kopfseitig gibt es einen Stub-Fallback über `page.dialogs`.
- Der Reader installiert seinen Handler auf `page.on_keyboard_event` und stellt
  beim Schließen den vorherigen wieder her – der Bibliotheks-Handler bleibt
  darunter erhalten.

## Goals / Non-Goals

**Goals:**

- Häufige Reader- und Verwaltungsaktionen ohne Maus erreichbar machen.
- Konventionen aus Browser/Editor/Dateimanager folgen, keine nackten
  Buchstaben-Shortcuts (Suchfeld-Konflikt).
- Eingaben in Textfeldern und modalen Dialogen nie stören.
- Kürzel auffindbar machen (F1-Hilfe + Tooltips) und testbar halten (reines
  Matching unabhängig von Flet-Events).

**Non-Goals:**

- Keine umbelegbaren Shortcuts/Konfiguration.
- Keine globalen OS-Hotkeys.
- Kein Bibliotheks-Zen (18b).
- Keine Shortcuts für Filter, Sortierung, Backup, Restore, Theme, About oder
  externes Öffnen.

## Decisions

**1. Reines Matching-Modul `epuby/ui/shortcuts.py`.**
`normalize_key()` (casefold, Leerzeichen entfernen, Aliase `Esc→escape`,
`Left/Right/Up/Down→arrow…`, `+`/`=`/`Add→plus`, `-`/`NumpadSubtract→minus`),
`event_combo(event)` und `matches(event, combo)` mit exakter Prüfung der
Modifier (`ctrl`, `shift`, `alt`, `meta`). Sonderfall `Strg+Plus`: auf
deutschen Layouts entsteht `+` nur mit Shift, daher werden für `plus`/`minus`
die Shift-Variante und `=` toleriert. `active_dialog(page)` liefert den obersten
offenen `ft.AlertDialog` (Snackbars ignorieren; Stub-Fallback `page.dialogs`),
`is_dialog_open(page)` ist dessen Bool-Variante. Die Keymaps liegen als
Konstanten `READER_SHORTCUTS` / `LIBRARY_SHORTCUTS` (Combo, Beschreibung) vor –
dieselbe Quelle für Handler, Hilfe-Dialog und Tooltips.

**2. Zentrale Handler, dünne Views.**
Der Bibliotheks-Handler wird nach dem Aufbau in `app.py` als
`page.on_keyboard_event` gesetzt; der Reader und der Detail-Dialog
überschreiben ihn wie bisher der Reader und stellen beim Schließen den
vorherigen Handler wieder her (idempotent, nur wenn noch der eigene Handler
gesetzt ist). Beide Handler prüfen zuerst `active_dialog(page)` und rufen dann
`matches(...)` auf. F1/Hilfe ist in beiden Handlern verdrahtet.

**3. Fokus-Guard im Suchfeld.**
`LibraryView` führt `_search_focused` über `on_focus`/`on_blur` am Suchfeld.
Solange es gesetzt ist, werden nur `Strg+F` (Fokus erneut anfordern) und
`F1` (Hilfe) behandelt; alle anderen Kürzel werden durchgelassen, damit
Texteingabe, `Strg+A`, `Entf`/`Backspace` normal funktionieren. `Esc` im
Suchfeld bleibt ebenfalls beim Textfeld (kein `blur()` in Flet).

**4. Reader-Aktionen über benannte Helfer.**
Die bestehenden Methoden werden so ergänzt, dass Slider-/Dropdown-Handler und
Shortcuts dieselben Helfer nutzen und Werte persistieren:
`_set_scheme(value)`, `_change_width_by(delta)` (setzt `reader.line_width`),
`_nudge_temperature(delta)` (setzt `reader.temperature`), `_toggle_zen()`.
Kapitel nutzen `_go(idx ± 1, save=True)`. Schrift nutzt `_change_font(±2)`.

**5. Hilfe-Dialog `epuby/ui/components/shortcuts.py`.**
`build_shortcuts_dialog(page)` erzeugt einen `ft.AlertDialog` „Tastenkürzel“
mit zwei Abschnitten (Bibliothek, Reader) aus den Keymap-Konstanten und einem
„Schließen“-Button. In der AppBar sitzt ein `IconButton` (`Icons.KEYBOARD`,
Tooltip „Tastenkürzel (F1)“). Tooltips der betroffenen Buttons werden um ihr
Kürzel ergänzt (z. B. „Importieren … (Strg+I)“, „Vorheriges Kapitel
(Alt+Links)“). Anzeige-Schreibweise deutsch: `Strg`, `Shift`, `Alt`, `Entf`.

**6. Dialogeigene Kürzel im Detail-Dialog.**
`open_detail` merkt sich beim Öffnen den vorherigen Handler und setzt einen
eigenen, der `Strg+S` abbildet. Der Handler löst nur aus, wenn
`active_dialog(page) is dlg` (nicht bei der darüberliegenden Lösch-Rückfrage).
Gespeichert wird über denselben `save()`-Pfad wie der „Speichern“-Button
(inkl. Schließen, `on_changed`, Snack). Beim Schließen (Speichern, Zurück,
Lesen, Löschen, zusätzlich `dlg.on_dismiss`) wird der vorherige Handler
wiederhergestellt; der „Speichern“-Tooltip nennt `Strg+S`.

**7. Tests ohne GUI.**
`tests/test_shortcuts.py` prüft Normalisierung/Aliase, exakte Modifier,
Dialog-Guard (AlertDialog blockiert, SnackBar nicht) und die Keymap-Abdeckung.
`tests/test_ui_smoke.py` ruft die Handler mit Fake-Events auf Stub-Pages auf
(Bibliothek: Suche-Fokus, Auswahl, Export/Delete-Callbacks, Guards; Detail:
`Strg+S` speichert/schließt, Guard bei Rückfrage, Handler-Wiederherstellung;
Reader: Kapitel, Zen, Schrift, Breite, Schema, Temperatur, Persistenz) und
prüft den Hilfe-Dialog.

## Risks / Trade-offs

- **Private Dialog-API:** `page._dialogs.controls` kann sich in künftigen
  Flet-Versionen ändern; Flet ist auf 1.1.4 gepinnt, der Test fängt Brüche
  beim Upgrade ab. Alternative (eigener Dialog-Zähler) würde alle
  `show_dialog`-Aufrufe umbauen – für den Nutzen zu invasiv.
- **Globale Events + Fokus:** Falls Flet künftig Events an fokussierte Controls
  konsumiert, greifen Kürzel dort nicht mehr – das ist das gewünschte
  Verhalten, die Guards bleiben kompatibel.
- **Tastaturlayouts:** `Strg+Plus` hängt vom Layout ab; Aliase für `+`/`=` und
  Toleranz von Shift mildern das. Sollte ein Label abweichen, bleibt der
  Toolbar-Button als Fallback.
- **Kein `Esc` zum Schließen von Dialogs:** Bestehende Dialoge schließen per
  Button; das wird nicht Teil dieses Changes (kein Verhaltensumbau).
- **Manuelle Abnahme nötig:** Ob die Events im gebauten Binary tatsächlich
  ankommen (Fokus/Fokusverlust), prüft der neue Punkt in der manuellen
  GUI-Checkliste.
