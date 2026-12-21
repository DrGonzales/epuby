# Design

## Context

Siehe `proposal.md` (Why/What) und die Deltas unter `specs/ui-library` sowie
`specs/keyboard-shortcuts`. Relevanter Ist-Stand:

- `LibraryView` hält `state["select_mode"]`, `select_mode` schaltet die
  Checkbox-Sichtbarkeit in `BookCard`/`BookRow` um, blendet die Filter-Toolbar
  aus und zeigt stattdessen die Auswahl-Leiste (`toolbar_area = Column([toolbar,
  selection_bar])`). `_toggle_selection` ändert die ID-Menge; `select_all_visible`
  und `clear_selection` aktualisieren die Ansicht gebündelt über `_update_items()`.
- `book_context_menu` trennt Primär- und Sekundärtap bereits sauber
  (`GestureDetector.on_tap` vs. `on_secondary_tap_up`, `secondary_trigger=None`).
  Der Kontextmenü-Scope wird beim Menüklick aus `_context_books` aufgelöst.
- Installiertes Flet 1.1.4: `TapEvent` enthält nur `kind`, `local_position`,
  `global_position` – **keine** `ctrl`-/`shift`-Flags. `Page.on_keyboard_event`
  liefert `KeyboardEvent(key, shift, ctrl, alt, meta)` ausschließlich für
  Key-Down-Ereignisse. `KeyboardListener` bietet `on_key_down`/`on_key_up`,
  erwies sich aber im Reader rund um die transformierte Lesefläche als
  Layout-/Transform-Problem (KONZEPT, Zen-Modus) und darf dort nicht um Inhalte
  gelegt werden.

## Goals / Non-Goals

**Goals:**

- Auswahl ohne Modus/Checkboxen, nur per Umrandung sichtbar; Toolbar bleibt
  immer sichtbar, Auswahl-Leiste erscheint darunter ab nicht-leerer Auswahl.
- Gestenlogik (Anker, Strg, Shift, Doppelklick) framework-frei und deterministisch
  testbar kapseln; Einzelklick bleibt sofort sichtbar.
- Modifier-Erkennung in der Bibliothek ohne Umbau der bestehenden Ansicht oder
  des Readers, mit Reset an Fokus-/Dialog-Grenzen.
- Rechtsklick und bestehende Auswahl-Scope-Regel unverändert erhalten.

**Non-Goals:**

- Keine Änderungen an Reader, DB-Schema, EPUB-Dateien, Massenaktionen oder
  Kontextmenü-Aktionen.
- Keine eigene Doppelklick-Verzögerung des Einzelklicks; kein `on_double_tap`.
- Keine Persistenz von Auswahl oder Anker über App-Neustarts.

## Decisions

### 1. Reine Auswahl- und Gestenlogik (`epuby/ui/selection.py`)

- Ein kleines, Flet-unabhängiges Modul bündelt den Zustand und die Auflösung:
  `ModifierState` (gedrückte Modifier aus Key-Down/Key-Up, `ctrl`/`shift`-
  Abfrage, `reset()`), `SelectionModel`/Helfer für Auswahl-ID-Menge + Anker
  (`anchor_id: int | None`) sowie die Gestenauflösung (`resolve_primary`).
- Semantik:
  - **Einfachklick** (ohne Modifier): Auswahl = `{id}`, Anker = `id`.
  - **Strg+Klick**: ID in Auswahl toggeln, Anker = `id` (auch beim Entfernen).
  - **Shift+Klick**: ist der Anker in der aktuell sichtbaren ID-Reihenfolge
    enthalten, wird die Auswahl durch den Bereich `[Anker … geklickt]`
    einschließlich ersetzt; Anker bleibt unverändert. Fehlt der Anker oder ist
    er nicht sichtbar, wird nur `{id}` gewählt und Anker = `id`.
  - **Doppelklick**: zwei Primärklicks ohne Strg/Shift auf dasselbe Buch innerhalb
    eines kurzen Zeitfensters (400 ms, `time.monotonic()`), gelten als
    Doppelklick und öffnen den Detail-Editor. **Kein** `ft.GestureDetector.on_double_tap`:
    Flutters Doppeltap-Erkennung würde jeden Einzelklick bis zum Ablauf des
    Fensters verzögern. Stattdessen läuft der erste Tap sofort durch die
    normale Auswahl und der zweite Tap im Fenster öffnet den Editor, ohne die
    Auswahl nochmals zu ändern. Nach dem Öffnen wird der Tap-Zeitstempel
    zurückgesetzt, damit ein dritter Schnellklick nicht erneut öffnet.
  - Zwei schnelle Klicks auf **verschiedene** Bücher sind zwei Einzelklicks
    (Buch-ID-Vergleich). Bei gedrücktem Strg/Shift wird kein Doppelklick
    angenommen; die Modifier-Gesten haben Vorrang (Strg vor Shift, falls beide
    gedrückt sind).
- **Warum:** Die UI-Reihenfolge (aktuelle gefilterte/sortierte Ansicht) bleibt
  allein in `LibraryView`; das Modul entscheidet deterministisch, ohne Flet-
  Events oder echte Uhrzeit. Tests können Zeit und Modifier direkt injizieren.

### 2. Anker- und Auswahllebenszyklus in `LibraryView`

- `state` hält weiterhin `selected: set[int]` und neu `anchor_id`; `state`
  verliert `select_mode`. `refresh()` pruned gelöschte IDs wie bisher und setzt
  einen Anker, dessen Buch nicht mehr existiert, auf `None` zurück. Suche,
  Filter, Sortierung und Ansichtswechsel bauen die Kachel-/Zeilen-Handles neu
  auf, behalten aber Auswahl und Anker. Ein ausgeblendeter Anker bleibt formal
  erhalten und wird erst beim Shift-Klick als „nicht sichtbar“ behandelt;
  `select_all_visible` lässt einen gültigen Anker stehen, `clear_selection`
  setzt ihn auf `None`.
- Die sichtbare Reihenfolge für Shift-Bereiche ist die Reihenfolge der gerade
  angezeigten Bücher (`_shown_books()` bzw. Keys von `_items`). Raster und Liste
  nutzen dieselbe Buchfolge.
- `refresh()` erzeugt weiterhin `book_card`/`book_row` mit `selected=` und
  `on_primary`-Callback; die Gestenauflösung passiert beim Klick in der View,
  nicht im visuellen Widget. Dadurch können Strg/Shift-Status, Anker und
  Doppelklick-Zeitfenster zentral auf den aktuellen Zustand zugreifen.
- Menü-Scopes bleiben unverändert dynamisch: `_context_books(b)` prüft beim
  Menüklick `b.id in state["selected"]` und liefert aktuelle `Book`-Objekte.
  Rechtsklick löst keinen Primärpfad aus.

### 3. Umrandung statt Checkboxen, gezielte Control-Patches

- `BookItem` verliert `checkbox`, `checkbox_host`, `select_mode` und
  `set_select_mode`. Es hält `control` (Card bzw. ListTile) und
  `set_selected(selected, update=True)`, das ausschließlich die `shape` setzt:
  `RoundedRectangleBorder(radius=12, side=BorderSide(width=2, color=SEED))` für
  ausgewählte und eine transparente/breite-0-Variante mit gleichem Radius für
  nicht ausgewählte Kacheln/Zeilen. Gleicher Radius und Formrand ändern die
  Layoutgröße nicht (kein Sprung); nur die Farbe/Strichstärke visualisiert die
  Auswahl. `Card.show_border_on_foreground` bleibt aktiv, damit die Umrandung
  über dem Cover liegt.
- Die Checkbox-Spalte in `book_row` und das Stack-Overlay in `book_card`
  entfallen; die führende Cover-/Textstruktur bleibt sonst unverändert.
- Auswahländerungen aktualisieren nur geänderte Handles (`item.set_selected`),
  die Auswahl-Leiste und ggf. das betroffene Control per `_update(item.control)`
  (gesammelt/gebündelt pro Aktion). `refresh()` bleibt der einzige Komplett-
  Neuaufbau (Suche/Filter/Sortierung/Ansicht). **Warum:** kein Flackern, keine
  Positionssprünge, stabile Control-Identität für Smoke-Tests.

### 4. Auswahl-Leiste und Toolbar

- `toolbar_area` bleibt `Column([toolbar, selection_bar])`. `toolbar` wird nie
  mehr ausgeblendet; `selection_bar.visible` wird aus `bool(selected)` abgeleitet
  (nicht mehr aus `select_mode`). Anzahl, Button-Enabled-Zustände und Sichtbarkeit
  werden in `_refresh_selection_bar` gesetzt und die Leiste per `_update`
  gepatcht. Bei leerer Auswahl verschwindet nur die Leiste; „Alle sichtbaren“
  und „Aufheben“ bleiben in der Leiste.
- AppBar `select_btn`, `LibraryView.select_btn`, `toggle_select_mode`,
  `_select_all_in_mode`, `_escape_selection` und der `Strg+Shift+A`-Zweig
  entfallen. `Strg+A` ruft direkt `select_all_visible()` auf; `Esc` ruft bei
  nicht-leerer Auswahl `clear_selection()` auf. Der Dialog-Guard und der
  Suchfokus-Schutz in `on_keyboard` bleiben davor unverändert.
- `LIBRARY_SHORTCUTS` in `shortcuts.py` und der Hilfe-Dialog ergeben sich aus der
  zentralen Keymap: `Strg+Shift+A` entfernen, `Strg+A` als „Alle sichtbaren
  auswählen“ und `Esc` als „Auswahl aufheben“ formulieren. Tooltips der
  Auswahl-Leiste nennen weiterhin `Strg+A`/`Esc`.

### 5. Modifier-Erkennung in Flet 1.1.4

- Da `TapEvent` keine Modifier trägt und `Page.on_keyboard_event` nur Key-Down
  liefert, wird ein schlanker `ModifierTracker` (`epuby/ui/components/modifiers.py`)
  als nicht-expandierender 1×1-Begleiter in einem `Stack` der Bibliotheksansicht
  gemountet (`ft.KeyboardListener` mit `autofocus=True`, `content=ft.Container(
  width=1, height=1)`, `on_key_down`/`on_key_up`). Er wird **nicht** um Kacheln,
  Listen oder Reader-Inhalte gelegt, damit der bekannte Layout-/Transform-Fehler
  nicht greift.
- Der Tracker pflegt die gedrückten Modifier aus `KeyDownEvent`/`KeyUpEvent`
  (Schlüsselnamen `Control`/`Shift`/`Meta`/`Alt` inkl. Links/Rechts-Varianten,
  Repeat ignorieren). Zusätzlich synchronisiert der Page-Keyboard-Handler die
  sichtbaren `ctrl`/`shift`-/`meta`/`alt`-Flags eines Key-Down-Events, damit ein
  verloren gegangenes Key-Up spätestens beim nächsten Tastendruck korrigiert
  wird.
- Fokuslebenszyklus: Nach dem Anzeigen der Bibliothek (auch Rückkehr aus Reader/
  Detail) und nach dem Verlassen des Suchfelds wird der Tracker per `page.run_task`
  fokussiert. Beim Fokus des Suchfelds, beim Öffnen eines Dialogs, beim Wechsel
  in Reader/Detail und beim Verlassen der Bibliothek wird der Tracker-Zustand
  zurückgesetzt. Klicks auf Kacheln/Zeilen verschieben den Fokus nicht (die
  `GestureDetector`-Primärfläche ist fokusfrei), sodass Key-Up während einer
  Klick-Serie ankommt.
- **Warum diese Lösung:** Ein reines Key-Down-Latching über
  `Page.on_keyboard_event` kennt kein Key-Up und würde nach dem Loslassen von
  Strg den nächsten normalen Klick fälschlich als Strg-Klick behandeln. Ein
  `KeyboardListener` um den gesamten Seiteninhalt birgt den Reader-/Layout-
  Befund. Der 1×1-Begleiter liefert echte Key-Up-Ereignisse, ohne das Layout zu
  beeinflussen; die Page-Synchronisation und Resets sind Sicherheitsnetz für
  Fokuswechsel.

### 6. Doppelklick-Timing und Verhalten

- Die View misst die Zeit zwischen Primärklicks selbst (`time.monotonic()`,
  injizierbare Uhr für Tests) statt `on_double_tap` zu registrieren. Schwelle
  400 ms auf demselben Buch. Der erste Klick wendet die normale Auswahlgeste
  sofort an; der zweite Klick im Fenster öffnet nur den Detail-Editor (ohne
  erneute Auswahländerung) und setzt den letzten Tap zurück.
- Damit ist der Einzelklick unverzögert; bei einem Doppelklick auf ein nicht
  ausgewähltes Buch ist es unvermeidlich, dass der erste Klick die Auswahl
  zunächst auf dieses Buch setzt, bevor der Editor öffnet. Bei einem Doppelklick
  auf ein bereits ausgewähltes Buch in einer Mehrfachauswahl kollabiert der erste
  Klick die Auswahl auf dieses Buch; das ist die direkte Folge der geforderten
  sofortigen Einfachklick-Semantik und wird in der GUI-Checkliste geprüft.
- Ein Doppelklick mit gedrücktem Strg/Shift öffnet keinen Editor (Modifier-Gesten
  haben Vorrang); zwei schnelle Klicks auf verschiedene Bücher bleiben zwei
  Einzelklicks.

## Risks / Trade-offs

- [Flet 1.1.4 `KeyboardListener` könnte auch als 1×1-Begleiter Layout- oder
  Fokusprobleme zeigen] → Nicht um Inhalte/Reader legen; im Stack auf 1×1
  begrenzen; Fokus nach Suchblur/Rückkehr aktiv wiederherstellen; Reset bei
  Fokus-/Dialogwechseln; zusätzlich Page-Key-Down-Flags synchronisieren;
  manueller GUI-Punkt für Strg/Shift-Klick, Loslassen und Fokuswechsel.
- [Key-Up geht bei Fokusverlust (z. B. offener Dialog, Suchfeld) verloren] →
  Tracker bei Fokus-/Dialogwechseln zurücksetzen und beim nächsten Key-Down aus
  den Modifier-Flags synchronisieren; Klicks während Dialog offen blockiert der
  bestehende Guard ohnehin.
- [Doppelklick-Schwelle kann je nach System/präferierter Doppelklickzeit
  abweichen] → 400-ms-Fenster zentral als Konstante, per Test mit injizierter
  Uhr abgesichert; GUI-Prüfpunkt; Einzelklick bleibt unabhängig von der Schwelle
  sofort wirksam.
- [Umrandung könnte Layout verschieben oder Cover überdecken] → gleicher Radius
  und Shape-Rand ohne Breitenänderung, `show_border_on_foreground=True`; Smoke-
  Test prüft Shape/Side; GUI-Sichtprüfung.
- [Shift-Bereich bei wechselnder Filter-/Sortierreihenfolge oder gelöschtem
  Anker] → Bereich stets aus aktueller sichtbarer ID-Reihenfolge bilden, Anker
  bei fehlender/ausgeblendeter ID auf Einzelbuch-Fallback; Anker beim Prune
  bereinigen.
- [Alte Tests/Tooltips erwarten Auswahl-Modus/Checkboxen/`Strg+Shift+A`] →
  Tests und zentrale Keymap zusammen mit der UI umstellen; `Strg+A`- und
  `Esc`-Tests decken die neue Semantik ab.

## Migration Plan

Keine Daten- oder Schema-Migration nötig: Auswahl und Anker sind reiner
Sitzungszustand der UI, die DB bleibt unverändert. Rollback entfernt
`selection.py`/`modifiers.py`, stellt Checkbox-/Modus-Code wieder her und setzt
`LIBRARY_SHORTCUTS`/Doku zurück; es entstehen keine persistenten Daten.
