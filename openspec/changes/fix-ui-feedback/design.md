# Design

## Context

Siehe `proposal.md` (Why) und die Deltas unter `specs/`. Relevanter Ist-Stand:

- `book_card`/`book_row` kapseln Primärgesten selbst; `LibraryView._menu_for` wrappt
  sie in ein `ft.ContextMenu`. `_toggle_selection` ruft bisher `refresh()` auf und
  baut Raster/Liste komplett neu; die Menü-Callbacks halten zudem eine Momentaufnahme
  der Auswahl. Ein Rechtsklick kann dadurch die Auswahl ändern, den Neuaufbau auslösen
  und das gerade öffnende Kontextmenü verlieren.
- `ReaderView._load_settings` liest `reader.scheme` mit Fallback `"hell"`. Das
  App-Theme liegt in `page.theme_mode` (`DARK`/`LIGHT`); `reader.scheme` wird nur
  beim ausdrücklichen Schemawechsel gespeichert.
- `epuby/ui/shortcuts.py` liefert `active_dialog` (oberster offener `AlertDialog`,
  Snackbars ignoriert) und `is_dialog_open`. Alle Tastatur-Handler kehren bei offenem
  Dialog früh zurück; der Detail-Dialog hat einen eigenen Handler und stellt den
  vorherigen Handler beim Schließen wieder her. `F1`-Hilfe und Keymaps kennen `Esc`
  bisher nur für Auswahlmodus und Zen.
- `main()` setzt Fenstergröße fest auf 1280×860, Minimum 960×620. Die `settings`-
  Tabelle ist vorhanden. Flet 1.1.4 bietet `Window.on_event` mit
  `WindowEventType.RESIZED`/`CLOSE` sowie `width`, `height`, `min_*`, `full_screen`,
  `minimized`, `maximized`; `CLOSE` ist nur bei `prevent_close` zuverlässig
  abfangbar.

## Goals / Non-Goals

**Goals:**

- Rechtsklick und Primärtap sind getrennt; die Auswahl-Scope-Regel gilt immer
  gegen den aktuellen Auswahlstand. Auswahländerungen aktualisieren gezielt.
- Der Reader leitet sein Start-Schema nur bei fehlendem/ungültigem gespeichertem
  Schema vom App-Theme ab, ohne dieses abzuleiten oder zu persistieren.
- Ein zentraler `Esc`-Pfad schließt den obersten modalen Dialog auf demselben Weg
  wie dessen Abbrechen/Schließen, mit definierten Ausnahmen.
- Die Fenstergröße wird framework-frei geladen/begrenzt/gespeichert und in der
  UI an Flet-Events gebunden; keine Schema-Migration.

**Non-Goals:**

- Keine Änderung an EPUB-Dateien, DB-Schema, Import/Export/Backup-Format oder
  Kontextmenü-Aktionen.
- Keine Persistenz von Verwaltungs-Theme, Fensterposition oder
  Maximiert-/Vollbildzustand; kein `prevent_close`-Abfangen.
- Keine Behandlung systemeigener Dateiauswahldialoge (deren `Esc` gehört dem OS).

## Decisions

### 1. Primär-/Sekundärtrennung und dynamischer Menü-Scope (Todo 33)

- Der Item-Wrapper in `context_menu.py` besitzt die Maus-Gestenlogik für Kacheln
  und Zeilen: genau ein `GestureDetector` mit getrenntem Primärtap (`on_tap`) und
  Sekundärtap (`on_secondary_tap_up`). `ContextMenu` öffnet nicht zusätzlich
  automatisch (`secondary_trigger=None`); der Sekundärtap ruft `menu.open(...)` an
  der Zeigerposition über `page.run_task` auf. Die visuellen Karten/Zeilen liefern
  nur noch Inhalt und Checkbox; Checkbox sowie Aktions-Buttons behalten ihre
  eigenen Handler. **Warum:** Damit kann ein Rechtsklick nie den Primär-Callback
  (`on_toggle`/`on_open`) auslösen, und es gibt keine konkurrierenden Trigger.
  Alternative „`ContextMenu`-Auto-Trigger behalten und nur `on_tap` unterdrücken“
  wurde verworfen, weil die genaue Weitergabe in Flet/Flutter nicht verlässlich
  kontrollierbar ist.
- Menüaktionen (`Exportieren`, `Löschen`, `Metadaten bearbeiten`) ermitteln ihren
  Buch-Scope erst beim Klick aus `self.state["selected"]`: Buch in der Auswahl →
  aktuelle Auswahlbücher, sonst genau das angeklickte Buch. Keine gespeicherte
  Buchliste in der Closure. **Warum:** Gezielte Updates bauen die Menüs nicht neu,
  eine Momentaufnahme wäre sonst veraltet.
- Karten/Zeilen liefern beim Rendern ein kleines Handle (Control + `set_selected`).
  `LibraryView` hält pro sichtbarem Buch ein Handle. `_toggle_selection` ändert
  Auswahlmenge, Handle des betroffenen Buchs und Auswahl-Leiste; `select_all_visible`
  und `clear_selection` aktualisieren nur vorhandene Handles. Suche, Filter,
  Sortierung und Ansichtswechsel bauen weiterhin neu auf und setzen die Map zurück.
  **Warum:** Kein Komplett-Rebuild, kein Flackern, offene Menüs bleiben stabil;
  gleiche Mechanik deckt Mehrfachauswahl-Aktionen und Löschen ab.

### 2. Reader-Start-Schema aus dem App-Theme (Todo 34)

- `_load_settings` liest `reader.scheme` ohne Default. Ist der Wert in `SCHEMES`
  enthalten, gilt er (Vorrang). Fehlt er, ist er leer oder unbekannt, wird das
  aktuelle App-Theme abgebildet: `page.theme_mode == ft.ThemeMode.DARK` → `dunkel`,
  sonst → `hell`. Das Laden schreibt `reader.scheme` nicht zurück.
  **Warum:** Nur eine ausdrückliche Nutzerwahl soll dauerhaft gelten; ohne Wahl
  folgt der Reader beim Öffnen weiterhin dem aktuellen Verwaltungs-Theme.
- `_set_scheme` speichert wie bisher ausschließlich `reader.scheme` und ändert nur
  die Lesepalette; `page.theme_mode` wird nicht angefasst. Tests decken Dunkel/Hell,
  gespeichertes Sepia/Dunkel und unverändertes App-Theme ab.

### 3. Zentrales `Esc` für modale Dialoge (Todo 35)

- `shortcuts.py` erhält einen Helfer, der bei `Esc` den mit `active_dialog(page)`
  ermittelten obersten `AlertDialog` schließt. Dialoge können über einen optionalen
  Eintrag in `dialog.data` einen eigenen Schließen-Callback tragen oder als
  nicht per `Esc` schließbar markiert werden; ohne Eintrag ist der Standard
  `page.pop_dialog()` (entspricht Abbrechen/Schließen). `SnackBar` bleibt durch
  `active_dialog` ausgeschlossen. Der Import-Fortschrittsdialog wird als
  nicht schließbar markiert; `Esc` wird dort konsumiert, ohne den Import zu stören.
- Der Detail-Dialog registriert sein vorhandenes `close` (Handler wiederherstellen
  + `pop_dialog`) als `Esc`-Callback. Verschachtelte Rückfragen haben keinen
  eigenen Callback und schließen nur sich selbst; ein weiteres `Esc` schließt den
  Detail-Dialog und stellt die Bibliotheks-Keymap wieder her. `on_dismiss` bleibt
  als Sicherheitsnetz. **Warum:** Zentraler Ablauf ohne Änderungen an jedem
  einzelnen Dialog; Spezial-Cleanup bleibt beim jeweiligen Dialog.
- Alle vorhandenen Handler (App-Bibliothekshandler, `LibraryView.on_keyboard`,
  Detail-Handler, Reader-Handler) rufen den Esc-Helfer vor ihrem bisherigen
  Dialog-Guard auf. Bei offenem Dialog werden andere Kürzel weiter blockiert;
  `Strg+S` im Detail gilt weiter nur, wenn der Detail-Dialog oberster ist. Im
  Reader schließt `Esc` bei offenem Dialog nur den Dialog, nicht Zen; in der
  Bibliothek bleibt die Auswahl unberührt. Ohne offenen Dialog bleibt das bisherige
  Verhalten (`Esc` verlässt Auswahlmodus bzw. Zen).
- Die Hilfe erhält einen eigenen Abschnitt „Dialoge“ mit `Esc` („Dialog schließen“)
  über eine neue `DIALOG_SHORTCUTS`-Konstante. **Warum:** `Esc` hat in Bibliothek
  und Reader bereits kontextspezifische Bedeutungen; ein eigener Abschnitt macht
  die dialogweite Bedeutung sichtbar, ohne die Eindeutigkeit der Keymaps zu brechen.

### 4. Fenstergröße persistent (Todo 36)

- Framework-freie Logik in `epuby/core/window.py`: Konstanten
  `DEFAULT_WIDTH=1280`, `DEFAULT_HEIGHT=860`, `MIN_WIDTH=960`, `MIN_HEIGHT=620`;
  Laden/Speichern der Schlüssel `window.width`/`window.height` über das Repository;
  Validierung (endliche positive Zahlen) und Begrenzung auf das Mindestmaß. Fehlt
  ein Wert, ist er leer, nicht parsebar oder nicht positiv, gilt das Standardpaar
  1280×860; gültige Werte unter dem Minimum werden auf 960×620 angehoben.
- In `app.py` wird die gespeicherte Größe nach Öffnen der Bibliothek/DB und vor dem
  ersten `page.add`/Update/Splash angewendet; Mindestgröße wird weiter gesetzt.
  `page.window.on_event` speichert bei `RESIZED` (nicht bei jedem `RESIZE`) und
  zusätzlich bei `CLOSE`, sofern geliefert, die aktuellen Maße — aber nur, wenn
  das Fenster weder `full_screen` (deckt Zen ab) noch `minimized` noch `maximized`
  ist und die Maße gültig sind. Fehler beim Lesen/Schreiben werden geloggt und
  beeinflussen den App-Start bzw. das Schließen nicht.
- `prevent_close` bleibt deaktiviert: Der native Schließen-Weg wird nicht
  abgefangen; `RESIZED` ist die verlässliche Speicherquelle, `CLOSE` nur
  Zusatzsicherung. **Warum:** `CLOSE` ist laut Flet-Doku nur bei
  `prevent_close` garantiert und wäre sonst invasiv; so bleibt das Fensterverhalten
  unverändert und die letzte Größe wird bereits beim Ändern persistiert.

## Risks / Trade-offs

- [Flet liefert `RESIZED`/`CLOSE` je nach OS/Window-Manager unterschiedlich] →
  Beide Events abdecken, `RESIZE` ignorieren, Fehler tolerant loggen; manueller
  GUI-Prüfpunkt für Ändern → Beenden → Neustart.
- [Gesten-Wrapper könnte Checkbox- oder Button-Klicks verschlucken] → Interaktive
  Kinder behalten eigene Handler; Smoke-Tests für Primär/Sekundär und manueller
  GUI-Test von Checkbox, Lesen/Export-Buttons und Rechtsklick.
- [Gezielte Updates können veraltete Menü-Scopes oder Handles hinterlassen] →
  Scope dynamisch beim Klick auflösen; Map bei jedem vollständigen `refresh()`
  neu aufbauen und gelöschte IDs bereinigen.
- [Dialoge ohne Esc-Registrierung oder Stub-Pages] → Standard ist `pop_dialog()`;
  `active_dialog` unterstützt bereits `_dialogs.controls` und `page.dialogs`;
  Import-Fortschritt wird explizit ausgenommen.
- [Abgeleitetes Reader-Schema könnte fälschlich gespeichert werden] → Laden bleibt
  schreibfrei; nur `_set_scheme` persistiert; Tests prüfen fehlenden Schlüssel nach
  Öffnen.

## Migration Plan

Keine Schema- oder Datenmigration: `window.width`/`window.height` sind optionale
Einträge in der bestehenden `settings`-Tabelle; fehlende Werte fallen auf 1280×860
zurück. Rollback entfernt lediglich die neuen Event-/Esc-/Theme-Anpassungen; alte
DB-Einträge stören ältere Versionen nicht.
