# Design: add-reader-pagination

## Context

`improve-reader-comfort` liefert die eigene Leseansicht, Typografie,
Farbschemata und die Leseposition (Kapitel + Scroll-Offset). Der Reader rendert
weiterhin einen `ft.Markdown` in einem scrollenden `Column`. Flet 1.1.4 bietet
keine API, um die gerenderte Höhe eines Markdown-Controls zu messen; `Markdown`
kann daher nicht selbst paginieren. `page.window.on_event` liefert
`WindowEventType.RESIZED`, `KeyboardListener` fängt Tastendrücke auf einem
Control-Teilbaum.

## Goals / Non-Goals

**Goals:**
- Seitenweises Lesen mit vor/zurück, Tastatur und Fortschritt
- Kein Textverlust und keine abgeschnittenen Seiten
- Stabile Leseposition über Kapitelwechsel, Moduswechsel und Neustart
- Umbruch bei Fenster-/Schriftänderung ohne Sprung an den Kapitelanfang
- Framework-unabhängiger, headless testbarer Paginierer

**Non-Goals:**
- Exakte Werktreue oder Silbentrennung wie in einem E-Book-Reader
- Animationen/Umblätter-Effekte, Spaltenlayout (zwei Seiten nebeneinander)
- Paginierung im externen Reader, Lesezeichen, Notizen, Zen-Modus

## Decisions

1. **Spike zuerst, Implementierung nur nach bestandenem Gate.**
   Der Spike vergleicht (a) Kapitel = Seite, (b) blockbasierte Schätzung,
   (c) WebView. (c) ist in Flet für Linux/Windows-Desktop nicht verfügbar und
   scheidet aus. (a) ist der Fallback, erfüllt aber „umblättern“ bei langen
   Kapiteln nicht. (b) wird prototypisch gebaut und an 3–5 echten EPUBs
   gemessen. Gate: kein Textverlust, keine abgeschnittenen Seiten, Seitenfüllung
   überwiegend 70–100 %, Umbruch eines 300-KB-Kapitels < 150 ms,
   Neuumbruch nach Resize < 300 ms. Ergebnis und Messwerte werden hier
   nachgetragen. Fällt (b) durch, wird (a) als „Kapitel-Seiten“ umgesetzt und
   die Grenzen dokumentiert; andernfalls bleibt Scrollen der Standard und
   dieses Change wird nicht ausgeliefert.

2. **Paginierer im Core, Rendering in der UI.**
   Neues Modul `epuby/core/pagination.py` ohne Flet-Import:
   - `split_blocks(markdown)` zerlegt an Leerzeilen in Blöcke und behält
     Überschriften, Listen, Blockquotes, Bilder, Code-Fences und Tabellen als
     Einheit.
   - `paginate(blocks, width, height, font_size)` schätzt pro Block die
     gerenderte Höhe und packt Blöcke in Seiten. `Page` enthält den
     Markdown-Text, `block_start` und `char_start`.
   - Höhenmodell: Zeichen pro Zeile aus nutzbarer Breite und mittlerer
     Zeichenbreite (≈ 0,5 × Schriftgröße für Serif), Zeilenhöhe 1,7 ×
     Schriftgröße, plus Blockabstände; Überschriften mit ihrer größeren
     Schriftgröße, Listen mit Einzug, Bilder mit gedeckelter Höhe.
   - Überlange Blöcke werden an Satz-, sonst an Wortgrenzen geteilt; nur
     pathologisch lange Tokens werden hart getrennt.
   - Eine Überschrift bleibt bei ihrem Folgeblock (einfache Waise-Regel).
   - Sicherheitsmarge: Seitenbudget = 92 % der verfügbaren Höhe, damit
     Schätzfehler nicht zu abgeschnittenem Text führen.

3. **Seitenrendering ohne Messen.**
   Der Reader rendert genau eine Seite als `ft.Markdown` in einem Container
   fester Höhe; kein Scrollen innerhalb der Seite. Blättern tauscht nur
   `value`. Seiten werden pro Kapitel und Layout-Signatur
   (Breite, Höhe, Schriftgröße) gecacht. Kapitel werden bei Bedarf paginiert;
   bei sehr langen Kapiteln ist der erste Umbruch die einzige spürbare Pause.

4. **Fortschritt und Seitengrenzen.**
   „Seite X von Y“ bezieht sich auf das aktuelle Kapitel; der Balken zeigt den
   Buchfortschritt als `(Kapitelindex + Seitenanteil) / Kapitelanzahl`.
   Weiter auf der letzten Seite wechselt zum nächsten Kapitel (Seite 1),
   Zurück auf Seite 1 zum vorherigen Kapitel (letzte Seite). Am Buchende ist
   Weiter deaktiviert.

5. **Tastatur über `KeyboardListener`, nicht global.**
   Nur die Lesefläche wird von einem `KeyboardListener` mit `autofocus=True`
   umschlossen; die Werkzeugleiste mit Kapitel-Dropdown bleibt außerhalb.
   Dadurch erreichen Pfeiltasten das Dropdown, ohne gleichzeitig zu blättern.
   Ein Klick auf die Lesefläche fokussiert den Listener erneut. Tasten werden
   tolerant verglichen (`ArrowRight`/`Arrow Right`, `PageDown`, `Space`).
   Kein `page.on_keyboard_event`, damit die Bibliothek unberührt bleibt.

6. **Neuumbruch bei Layoutänderung.**
   `page.window.on_event` reagiert auf `WindowEventType.RESIZED`, die
   Schriftgrößen-Buttons lösen denselben Pfad aus. Ein `asyncio`-Task mit
   ~200 ms Verzögerung und einem Generationenzähler entprellt mehrere Events;
   danach wird das aktuelle Kapitel neu paginiert und die Seite über den
   gespeicherten Zeichenfortschritt wiedergefunden. Die Fensterhöhe kommt aus
   `page.height`/`page.window.height` mit Fallback 720 px.

7. **Modus und Position.**
   `settings`-Schlüssel `reader.mode` (`pages` oder `scroll`). Nach bestandenem
   Spike ist `pages` der Standard; fehlt der Schlüssel, wird `pages` verwendet.
   `reading_positions` wird idempotent um `page INTEGER DEFAULT 0` und
   `progress REAL DEFAULT 0` erweitert (`_migrate` prüft `PRAGMA table_info`).
   `progress` ist der zeichenbasierte Kapitelfortschritt 0..1 und damit das
   gemeinsame Maß beider Modi:
   - Scrollen speichert `scroll_offset` (Pixel) und zusätzlich
     `progress = pixels / max_scroll_extent` aus dem `ScrollType.END`-Event.
   - Seiten speichern `page` und `progress = char_start / len(markdown)`.
   - Wiederherstellen im Seitenmodus sucht die Seite, deren Zeichenbereich
     `progress` enthält; `page` dient als Fallback, wenn `progress` fehlt.
   - Wechsel Scrollen → Seiten nutzt `progress`; Seiten → Scrollen scrollt
     näherungsweise auf `progress × geschätzte Inhaltshöhe`.
   Die Schätzung ist bewusst „näherungsweise“; ein Sprung innerhalb des
   Kapitels ist akzeptabel, ein Kapitelverlust nicht.

8. **Speichern.**
   Seitenmodus speichert nach jedem Blättern und beim Verlassen; Scrollmodus
   wie bisher bei `ScrollType.END` und beim Verlassen. Keine Schreibvorgänge
   pro Pixel. `delete_book` räumt über die bestehende Cascade auf.

## Risks / Trade-offs

- **Schätzfehler:** Flets Markdown kann Bilder, Tabellen und verschachtelte
  Listen anders layouten als das Modell. Die 92-%-Marge und der Spike mindern
  das; Restrisiko sind halb leere Seiten oder im Extremfall abgeschnittene
  Zeilen. Fallback ist Kapitel = Seite.
- **Performance:** Reines Python-Paginieren großer Kapitel kann hängen; das
  Gate fordert < 150 ms. Sonst wird das Kapitel in Chunks verarbeitet oder der
  Fallback greift.
- **Resize-Events:** Unter Linux können Resize-Events gehäuft kommen; die
  Entprellung verhindert Mehrfacharbeit. Bleibt ein Event aus, greift der
  Neuumbruch beim nächsten Kapitel-/Schriftwechsel.
- **Fokus:** `KeyboardListener` kann bei Klicks auf Links oder Dropdowns den
  Fokus verlieren; der Klick auf die Lesefläche fokussiert neu. Tastatur ist
  eine Komfortfunktion, Buttons bleiben die primäre Steuerung.
- **Positionstreue:** Der Moduswechsel ist zeichenbasiert geschätzt, nicht
  pixelgenau. Das ist in der Spezifikation als „näherungsweise“ festgehalten.

## Migration

`reading_positions` bekommt zwei additive Spalten; bestehende Zeilen erhalten
`page=0`, `progress=0` und bleiben gültig. Kein manueller Eingriff nötig.
`reader.mode` fehlt bei bestehenden Installationen und fällt auf `pages`
zurück, sobald der Spike bestanden ist.

## Testplan

- Core: Blockzerlegung (Fences, Listen, Bilder), kein Textverlust beim
  Paginieren, Seitenhöhen innerhalb des Budgets, Teilen überlanger Absätze,
  Überschriften-Waise, leeres Kapitel.
- DB: Migration einer alten `reading_positions`-Tabelle, `page`/`progress`
  speichern und lesen, Moduswechsel-Roundtrip.
- UI-Smoke: `ReaderView` im Seitenmodus mit Stub-Page konstruierbar,
  `_key_action()` als reine Funktion testbar (rechts/links/Bild/Leertaste,
  unbekannte Taste).
- Manuell: 3–5 echte EPUBs, Resize, Schriftgröße, Moduswechsel, Neustart,
  Kapitelgrenzen und Buchende.
