# Design: add-filter-counts

## Context

Siehe `proposal.md` – Warum. `Repository.authors()` und `languages()` liefern
bisher nur DISTINCT-Werte; `list_books()` baut die WHERE-Klausel aus Suchtext
(FTS5 mit LIKE-Fallback), Autor (JSON-`json_each`) und Sprache. Die UI baut die
Dropdowns in `refresh_filters()` neu und setzt die Optionen als
`ft.dropdown.Option(value, value)`. Flet-Dropdowns trennen Schlüssel und Label,
sodass ein Label mit Anzahl ohne Verhaltensänderung möglich ist.

## Goals / Non-Goals

**Goals:**
- Zähler in einer bzw. zwei SQL-Abfragen pro Refresh (kein N+1)
- Exakt dieselbe Treffermenge wie die Liste (FTS inkl. Fallback)
- Ausgewählter Wert bleibt bedienbar, auch bei 0 Treffern

**Non-Goals:**
- Zähler für Sortierung oder Tags/Genres
- Drill-down/Mehrfachauswahl, persistente Facetten-Caches
- Änderung der Such- oder Filter-Semantik selbst

## Decisions

1. **Gemeinsamer WHERE-Builder.** Die Filterlogik aus `list_books()` wird in
   eine private Hilfsfunktion gezogen (`_where(query, author, language)`), die
   SQL-Fragment + Parameter liefert und den FTS-Fehlerfall (LIKE) kapselt.
   Liste und Facetten nutzen dieselbe Quelle – Zähler und Ergebnis können nicht
   auseinanderlaufen.
   *Alternative:* Zähler in Python aus `list_books()` berechnen – einfach, aber
   lädt alle Zeilen und driftet bei künftigen Filtern.

2. **Facetten-Semantik: eigener Filter ausgenommen.** Autoren-Zähler filtern
   nach Suchtext + Sprache (ohne Autor); Sprach-Zähler nach Suchtext + Autor
   (ohne Sprache). „Alle“ zeigt die Gesamtzahl im jeweiligen Scope. Das ist die
   übliche Facetten-Erwartung: Nach Wahl eines Autors sieht man weiterhin alle
   Sprachen, aber nur die Bücher dieses Autors.
   *Alternative:* Zähler immer über den Gesamtbestand – ignoriert Suche/Filter
   und wirkt widersprüchlich zur Liste.

3. **API: zwei gezielte Methoden.** `Repository.author_counts(query, language)`
   und `language_counts(query, author)` liefern `list[tuple[str, int]]`
   (absteigend nach Anzahl, dann Name). `authors()`/`languages()` entfallen
   oder delegieren; die UI braucht nur noch die Counts. „Alle“-Summe ergibt sich
   aus der Anzahl der Bücher im Scope (separate `count_matching(...)`-Abfrage
   oder Summe der Facettenwerte – bei Mehrfachautoren ist die Summe größer,
   daher eigene COUNT-Abfrage).
   *Alternative:* ein Sammel-Dict – starr, wenn später weitere Facetten
   dazukommen.

4. **Label mit Anzahl, Schlüssel bleibt der Wert.** `ft.dropdown.Option(key,
   f"{key} ({n})")`; der Filter arbeitet weiter mit dem reinen Wert. „Alle“ wird
   zu `Option("", f"Alle ({total})")`.
   *Alternative:* Wert mit Anzahl als Schlüssel – würde Filtervergleiche und
   gespeicherte Zustände brechen.

5. **Gewählten Wert bei 0 Treffern ergänzen.** Fehlt der aktuell gewählte Wert
   in den Facetten (z. B. weil die Suche ihn ausschließt), hängt die UI
   `Option(value, f"{value} (0)")` an und lässt ihn ausgewählt. So bleibt
   sichtbar, warum die Liste leer ist, und der Filter springt nicht still um.

6. **Refresh-Zeitpunkt unverändert.** `refresh_filters()` wird bereits nach
   Suche/Filter/Import/Edit/Löschen bzw. `on_changed()` aufgerufen; die
   zusätzlichen Aggregat-Abfragen laufen dort mit. Kein neuer Event-Mechanismus.

## Risks / Trade-offs

- **Zwei zusätzliche Aggregat-Abfragen pro Refresh** → bei tausenden Büchern
  vernachlässigbar (indizierte Spalten, JSON nur für Autoren); falls nötig,
  später Cache pro Query-Hash.
- **FTS-Prefix-Suche in Facetten kann teurer sein als COUNT** → gleiche
  Treffermenge wie Liste, daher bewusst kein separates Volltext-Schema.
- **Autoren in JSON** → `json_each` + `COUNT(DISTINCT b.id)` verhindert
  Doppelzählung bei mehreren Nennungen; keine Schema-Änderung nötig.
- **Leere Sprache** → wird wie bisher nicht als Option geführt; „Alle“ umfasst
  sie weiterhin.

## Migration Plan

Keine Migration. Reine Leseabfragen + UI-Labels; Rollback = alte
`authors()`/`languages()`-Nutzung wiederherstellen.
