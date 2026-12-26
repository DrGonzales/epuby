# Design: Seitenblättern im Reader

## Context

`ReaderView` (`epuby/ui/views/reader.py`) rendert aktuell ein ganzes Kapitel als
einziges `ft.Markdown` in einer `ft.Column(scroll=ft.ScrollMode.AUTO, expand=True)`.
Gespeichert wird `scroll_offset` in `reading_positions`. Es gibt kein
Paginierungs-Widget für Markdown in Flet 1.1.4; `ft.Markdown` exponiert keine
eigene Inhaltshöhe. Siehe `proposal.md` für Motivation und Todo 32.

**Machbarkeitsprüfung (Flet 1.1.4, installierte API):**
`.venv/lib/python3.12/site-packages/flet/controls/scrollable_control.py` stellt
in `OnScrollEvent` `pixels`, `min_scroll_extent`, `max_scroll_extent`,
`viewport_dimension` sowie die abgeleiteten Properties `extent_before`,
`extent_after`, `extent_total` und `at_edge` bereit; `ScrollType.UPDATE` meldet
auch Änderungen von Inhalt/Viewport. `ScrollableControl.scroll_to(offset, delta,
duration)` verschiebt die Ansicht pixelgenau. Damit lässt sich die sichtbare
Fläche als Seitenfenster nutzen, ohne Textzeilen selbst zu schätzen.

## Goals / Non-Goals

**Goals:**
- Seitenfenster exakt in Höhe der sichtbaren Lesefläche, gemessen an der
  tatsächlich gerenderten Inhaltshöhe (Bilder, Überschriften, Tabellen inklusive).
- Fortlaufendes Blättern über Kapitelgrenzen hinweg, Tastatur + Klick-Zonen +
  Seitenanzeige, auch im Zen-Modus.
- Leseposition als `(chapter, page)` persistieren, idempotent und abwärtskompatibel
  zu bestehenden DBs und Backups.

**Non-Goals:** EPUB-Original-CSS, Zwei-Spalten-Layout, Lesezeichen,
Fortschrittsprozent, Änderungen an EPUB-Dateien, Umbau des Zen-Fensterhandlings.

## Decisions

1. **Layout-Messung statt Textzerlegung.** Die Seitenanzahl je Kapitel ergibt
   sich aus `ceil(inhaltshöhe / viewport_dimension)` (mindestens 1). Gemessen
   wird die tatsächlich gerenderte Höhe des `ft.Markdown`-Controls sowie die
   sichtbare Höhe des Scroll-Controls über `on_size_change` (Flet 1.1.4,
   `LayoutControl`); damit werden auch Fenster-Resize, Schriftgröße und
   Lesebreite ohne Scrollereignis erkannt. Ein dynamischer `bottom_spacer`
   füllt die letzte, ggf. kürzere Seite bis zur vollen Viewporthöhe auf
   (`seiten * viewport - inhaltshöhe`), sodass auch die letzte Seite exakt bei
   `page * viewport` liegt, nicht überlappt und nicht am Scroll-Maximum
   klemmt; die Offset-Rückrechnung vergleicht die tatsächlichen Seitenkanten.
   Hat ein neues Kapitel zufällig exakt dieselbe Höhe (kein Größenereignis),
   greift nach kurzer Frist ein Fallback mit der bekannten Höhe.
   *Alternativen:* Markdown in Blöcke zerlegen und Zeilenhöhen schätzen (scheitert
   an Bildern/Überschriften/Schriftarten); ganzes Buch in eine Column rendern
   (Speicher bei langen Büchern); WebView-Paginierung (auf Linux/Windows-Desktop
   mit Flet 1.1.4 nicht verfügbar, siehe KONZEPT §10).
   *Konsequenz:* weiterhin nur das aktuelle Kapitel im Control-Baum; `scroll_col`
   füllt mit `expand=True` die sichtbare Lesefläche und nutzt
   `scroll=ft.ScrollMode.HIDDEN`, damit `on_size_change` die tatsächliche
   Viewport-Höhe (inkl. Fenster-Resize) liefert, ohne dass eine Scrollleiste
   sichtbar ist.

2. **Framework-freie Seitenlogik in `epuby/ui/pagination.py`.** Analog zu
   `epuby/ui/selection.py` kapseln reine Funktionen/Datenstrukturen:
   `page_count(extent, viewport)`, `page_offset(page, viewport)`,
   `page_from_offset(offset, viewport)`, `clamp_page`,
   `next_position`/`prev_position` über die Kapitel-Seitenzahlen hinweg
   (Rückgabe `(chapter, page)` oder `None` an den Buchgrenzen) und
   `page_label`. So sind Grenzfälle ohne Flet testbar.

3. **Navigation & Synchronisation.** Explizites Blättern setzt `state["page"]`,
   ruft `scroll_to(offset=page * viewport, duration=180)` und speichert die
   Position sofort. Beim Kapitelwechsel wird der alte Scroll-Offset sofort auf
   0 zurückgesetzt, bevor der neue Inhalt sichtbar wird; bis zur neuen
   Höhenmessung werden Seitenwechsel und Scroll-Endereignisse ignoriert, damit
   ein verspätetes Ereignis des alten Kapitels nicht mitten in das neue springt.
   `on_scroll` dient nur noch dem Einrasten nach Benutzer-Scrollen
   (Mausrad/Touch): am Ende einer Benutzerbewegung wird die nächste Seite aus
   dem Offset abgeleitet und auf die Seitenkante gesnappt. Eigene
   `scroll_to`-Aufrufe und layoutbedingte Scrollmeldungen werden während des
   Setups ignoriert. Bei Fenstergröße-, Schriftgröße- oder Breitenänderung wird
   die Seitenzahl anhand der neuen Messung berechnet, die aktuelle Seite
   begrenzt und der Offset nachgeführt; andere Kapitel werden dafür als nicht
   mehr vermessen markiert.
   Ein `KeyboardListener` um den Inhalt wird bewusst nicht verwendet (bekannter
   Layout-Befund in Flet 1.1.4, siehe Phase H); `page.on_keyboard_event` bleibt
   die einzige Tastaturquelle.

4. **Klick-Zonen.** Zwei schmale, transparente `ft.GestureDetector`-Streifen
   (je ~56 px) am linken/rechten Rand des `reading_stack` blättern zurück/vor;
   die Mitte bleibt für Textauswahl und interne Links frei. Inaktive Zonen
   (Buchanfang/-ende) lösen nichts aus. Die Zonen liegen unter der
   Zen-Ausstiegsschaltfläche und sind auch im Zen-Modus aktiv.

5. **Datenmodell-Migration.** `reading_positions` erhält eine Spalte
   `page INTEGER NOT NULL DEFAULT 0` (additiv in `schema.sql` und in
   `Repository._migrate()` über `PRAGMA table_info`). `scroll_offset` bleibt als
   Spalte für alte Backups erhalten, wird aber nicht mehr beschrieben.
   `save_reading_position(book_id, chapter, page)` und `get_reading_position`
   arbeiten mit `(chapter, page)`; bestehende Zeilen starten auf Seite 0.
   Das Backup-Zip-Format ändert sich nicht; alte Sicherungen werden beim
   Restore über `_migrate()` auf den neuen Stand gebracht.

6. **Tastatur & Hilfe.** `Bild auf`, `Bild ab`, `Leertaste`, `Pfeil hoch`,
   `Pfeil runter` werden im Reader-Handler auf Seitenwechsel gelegt;
   `Alt+Links`/`Alt+Rechts` bleiben Kapitelwechsel. `F1`-Hilfe
   (`epuby/ui/components/shortcuts.py`), Tooltips, README-Tabelle und
   manuelle GUI-Prüfpunkte werden entsprechend aktualisiert.

## Risks / Trade-offs

- **[Risiko] `on_size_change` ist gedrosselt (`size_change_interval=10`) und
  die Seitenzahl ist bei schnellen Resize-/Schriftänderungen kurz veraltet** →
  Mitigation: jede gemeldete Endgröße löst eine Neuberechnung aus, Seitenzahl
  wird begrenzt und der Offset nachgeführt; während Kapitelwechseln werden
  Eingaben bis zur Messung zurückgehalten; kein Absturz bei `viewport <= 0`
  (Fallback auf Default-Seitenhöhe).
- **[Risiko] Kein pixelgenauer Zeilenumbruch bei sehr großen Bildern/Tabellen**
  → Mitigation: messbare Extents statt Schätzung; Seitenfenster springt um
  genau eine Viewporthöhe, Überlänge wird als weitere Seite gezählt.
- **[Risiko] Alte Lesepositionen verlieren die feine Scrollposition** →
  Mitigation: Kapitel bleibt erhalten, Seite 0 als dokumentierter Fallback;
  keine Datenbereinigung nötig.
- **[Risiko] Headless nicht visuell prüfbar** → Mitigation: Tests für
  Seitenlogik, View-Steuerung und DB-Migration plus explizite GUI-Prüfpunkte
  in der README-Checkliste.

## Migration Plan

1. Schema/Migration und Repository-API umstellen (rückwärtskompatibel zu Alt-DBs
   und Backups).
2. Framework-freie Seitenlogik + Tests.
3. `ReaderView` umstellen, Tastatur/Klick-Zonen/Seitenanzeige ergänzen,
   bestehende Reader-Tests anpassen und neue Szenarien abdecken.
4. Hilfe, README, KONZEPT, Todo 32 (abgehakt) und Specs aktualisieren.
5. Rollback: Rückkehr zum vorherigen Commit; additive `page`-Spalte bleibt
   ohne Folgen in Alt-DBs (wird ignoriert).
