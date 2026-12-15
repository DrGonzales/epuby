# Design: add-reader-zen

## Context

`ReaderView` (`epuby/ui/views/reader.py`) besitzt eine eigene `AppBar` sowie
einen `control`-Baum aus Werkzeugleiste, Trennlinie und Lesefläche; `open_reader`
tauscht `page.appbar` und `page.controls` gegen die Bibliothek. Flet 1.1.4
bietet `page.window.full_screen`, `ft.KeyboardListener` mit `autofocus`/`focus()`
und `ft.Stack` für überlagerte Controls. UI-Tests konstruieren die View mit
einer Stub-Page ohne echtes Fenster.

## Goals / Non-Goals

**Goals:**
- Ablenkungsfreies Lesen mit Vollbild und ohne Leisten
- Jederzeitiger, sichtbarer und tastaturgestützter Ausstieg
- Kein Verlust von Kapitel, Leseposition oder Lesedesign
- Kleine, lokal begrenzte Änderung ohne neuen View-Stack

**Non-Goals:**
- Zen-Modus für die Bibliothek/Verwaltung
- Persistenter Zen-Start oder ein eigener Einstellungs-Schlüssel
- Mauszeiger-Ausblenden, Animationen, Auto-Hide der Leisten bei Mausbewegung
- Änderungen an Typografie, Farbschema oder Paginierung

## Decisions

1. **Zen als Zustand der bestehenden `ReaderView`, kein separater View.**
   Ein zusätzlicher View-Stack würde die bestehende AppBar-/Controls-Tauschlogik
   duplizieren; ein eigener Zen-Screen müsste Lesefläche und Scrollzustand neu
   aufbauen. Stattdessen hält `state["zen"]` den Modus, und `_enter_zen()` /
   `_exit_zen()` schalten nur die Chrome-Elemente um.

2. **Leisten ausblenden statt Baum neu bauen.**
   `page.appbar = None`, `toolbar.visible = False`, `divider.visible = False`;
   die Lesefläche bleibt an Ort und Stelle. Dadurch bleiben Markdown-Inhalt,
   Scrollposition und Fokus erhalten. Alternative: `page.controls` neu
   zusammensetzen – würde Scrollzustand und zusätzliche Updates kosten.

3. **Vollbild merken und bestmöglich wiederherstellen.**
   Beim Eintritt wird `page.window.full_screen` in `_fullscreen_before`
   gesichert und auf `True` gesetzt, beim Austritt auf den gemerkten Wert
   zurückgesetzt; danach `page.update()`. Ignoriert ein Window-Manager den
   Wunsch, bleibt der Zen-Modus mit ausgeblendeten Leisten nutzbar – Vollbild
   ist eine Verstärkung, keine Voraussetzung. Alternative: nur Leisten
   ausblenden (weniger immersiv) oder `frameless` (größeres Risiko für
   Fensterdekoration und Fokus).

4. **Zwei Ausstiegswege: sichtbare Schaltfläche und Escape.**
   Die Lesefläche wird in einen `ft.Stack` gelegt; oben rechts liegt eine
   dezente `IconButton`-Ausstiegs-Schaltfläche, die nur im Zen-Modus sichtbar
   ist. Für Escape hängt an `page.on_keyboard_event` ein Handler, solange die
   `ReaderView` offen ist; er wird in `close()` wieder auf den vorherigen Wert
   zurückgesetzt. Alternative war ein `ft.KeyboardListener` um die Lesefläche;
   der bricht in Flet 1.1.4 mit `expand=True` im Reader-Layout das Rendering
   („TransformLayer … invalid matrix“, Lesefläche landet oben links), daher
   verworfen. Ein reiner globaler Handler ohne Aufräumen hätte die Bibliothek
   dauerhaft mitbelauscht.

5. **Verlassen ist defensiv.**
   `close()` ruft zuerst `_exit_zen()` auf, bevor Position gespeichert und
   `on_close()` ausgeführt wird. So kann ein programmatisches Schließen oder
   ein späterer Rückweg das Fenster nicht im Vollbild zurücklassen.

6. **Sitzungsbezogen, nicht persistiert.**
   Zen startet immer `False`; es gibt keinen `settings`-Schlüssel. Ein
   persistenter Zen-Start wäre eine Falle, wenn Nutzer den Ausstieg vergessen.

7. **Position und Design bleiben unangetastet.**
   Es findet kein Kapitelwechsel und kein `scroll_to(0)` statt. Durch das
   Ausblenden der Leisten wächst die Lesefläche; der gespeicherte Pixel-Offset
   bleibt näherungsweise gültig. Die Palette wird auf die schwebende
   Schaltfläche angewendet (Hintergrund halbtransparent, Icon in Textfarbe).

## Risks / Trade-offs

- **Window-Manager ignoriert Vollbild** → Die Leisten sind trotzdem ausgeblendet,
  Escape und die Schaltfläche funktionieren; der Modus bleibt nutzbar.
- **Fokusverlust des Tastatur-Handlers** nach Fokuswechsel aus der App →
  Die sichtbare Ausstiegs-Schaltfläche bleibt als primärer Weg; der Hinweis
  nennt beide Möglichkeiten.
- **Schaltfläche überdeckt Text** bei sehr schmalem Fenster → Sie ist klein,
  halbtransparent und sitzt im oberen Randbereich; die maximale Lesebreite
  (900 px) lässt rechts meist Rand.
- **Vollbild wird extern beendet** (Window-Manager/F11) → Die Leisten bleiben
  im Zen-Modus ausgeblendet, Escape beendet ihn; ein automatisches Nachziehen
  ist nicht nötig.
- **Unterschiedliches Vollbildverhalten je Plattform** → Der Code behandelt
  Vollbild als Best-Effort und testet den Zustandswechsel headless; der
  manuelle Smoke-Test prüft Linux.

## Migration

Keine. Es werden weder Schema noch `settings` erweitert; bestehende Reader
starten unverändert im normalen Modus.

## Testplan

- UI-Smoke mit Stub-Page inklusive `window.full_screen`: Eintritt blendet
  AppBar/Werkzeugleiste aus und setzt Vollbild; Austritt stellt beides wieder
  her; vorher aktives Vollbild bleibt nach dem Austritt aktiv.
- `close()` aus dem Zen-Modus stellt Leisten und Vollbild vor dem Rückweg
  wieder her.
- Ein neu konstruierter `ReaderView` startet ohne Zen-Zustand.
- Manuell: Eintritt über die Kopfleiste, Vollbild prüfen, scrollen, Escape und
  Schaltfläche, Zurück zur Bibliothek, Reader erneut öffnen.
