# Proposal: add-filter-counts

## Why

Die Autor- und Sprachfilter listen nur Werte ohne Anzahl (todos.md 16). Bei
hunderten Büchern ist nicht erkennbar, wie viele Treffer ein Filter liefert –
das erschwert die Auswahl und lässt leere bzw. überfüllte Kategorien raten.
Facetten-Zähler machen die Sammlung auf einen Blick einschätzbar.

## What Changes

- **Anzahl in den Filtern:** Autor- und Sprach-Dropdown zeigen `Wert (n)`;
  „Alle“ zeigt die Gesamtzahl der aktuell passenden Bücher.
- **Facetten-Semantik:** Die Anzahl eines Filters berücksichtigt den aktuellen
  Suchtext und den jeweils anderen Filter (Autor-Zahlen bei aktivem
  Sprachfilter, Sprach-Zahlen bei aktivem Autorfilter) – klassisches Faceting.
- **Aktualität:** Zähler werden bei Refresh (Suche, Filter, Import, Edit,
  Löschen) neu berechnet; der aktuell gewählte Wert bleibt auch bei 0 Treffern
  in der Liste, damit der Filter nicht still zurückspringt.
- **Out-of-Scope:** Genre-/Tag-Filter (todos.md 19), Mehrfach-Auswahl von
  Autoren, Sortierung nach Anzahl, Sprachcode-Normalisierung (todos.md 15,
  bewusst nicht Teil dieses Changes).
- **Scope:** ausschließlich todos.md 16 (Filter mit Anzahl).

## Capabilities

### New Capabilities

- (keine)

### Modified Capabilities

- `search-filter`: Filter-Dropdowns zeigen Facetten-Zähler, die Suche und den
  jeweils anderen Filter berücksichtigen.

## Impact

- `epuby/db/repository.py`: Facetten-Abfrage (Autoren über `json_each`,
  Sprachen gruppiert) unter Berücksichtigung von FTS-Suche und Filtern.
- `epuby/ui/views/library.py`: Dropdown-Optionen mit Anzahl, Refresh der Zähler.
- `tests/`: Repository-Facetten (Suche/Filter-Kombinationen, leere Werte,
  gewählter Wert bei 0 Treffern) und UI-Aufbau der Optionen.
- Keine Schema-Änderung, keine neuen Abhängigkeiten.
