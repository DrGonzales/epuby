# Design

## Direktanlage im Zuordnungsdialog

`open_assign_collections_dialog` wird von einem statischen Inhalt auf einen
kleinen Zustandsdialog umgestellt: Eingabefeld, Fehlertext, Scrollliste und
`rebuild()`. Die Anlage nutzt `Repository.create_collection` (Trimmen,
Leer-/Dublettenprüfung) und ordnet danach mit `add_books_to_collection` die
Ziel-IDs zu. `on_changed` aktualisiert Toolbar-Filter und Raster hinter dem
Dialog; die Dialogliste wird direkt neu aufgebaut. Der Leerhinweis bleibt
sichtbar, solange keine Sammlung existiert, und nennt zusätzlich den Weg über
„Sammlungen verwalten …“.

## Kachel-Cache

`LibraryView` hält einen Cache `book_id -> (signature, BookItem, wrapper)`.
Die Signatur umfasst alle im Buchobjekt sichtbaren bzw. für Aktionen relevanten
Felder (Titel, Autoren, Serie, Tags, Sprache, Verlag, Datum, Identifier,
Beschreibung, Cover, Datei, Exportzeit). Beim Refresh werden unveränderte
Signaturen wiederverwendet; nur neue oder geänderte Bücher erhalten eine neue
Kachel samt Kontextmenü. Die Auswahlumrandung wird bei Wiederverwendung aus dem
aktuellen Zustand gesetzt. Beim Löschen werden die Cache-Einträge entfernt, bei
Restore geleert.

## Gebündelte Updates und Pruning

`_sync_selection_ui` sammelt geänderte Kacheln. Bei genau einer Änderung wird
weiterhin nur diese Kachel aktualisiert; bei mehreren wird das Raster einmal
aktualisiert. Die Auswahl-Leiste folgt separat. `refresh()` fragt für Pruning
nur `existing_book_ids(selected ∪ anchor)` ab, statt `Library.books()` ohne
Filter zu laden. `Repository.existing_book_ids` nutzt eine `IN`-Abfrage mit
deduplizierten IDs.

## Messung

Referenz: Kopie der lokalen DB mit 956 Büchern. Vor der Änderung kostete ein
vollständiger `refresh_filters()` + `refresh()` etwa 0,85–0,9 s, davon rund
0,7 s für Kacheln und Kontextmenüs; zwei vollständige Buchabfragen kosteten
zusätzlich etwa 0,05 s. Nach der Änderung (Headless-Benchmark, gleicher Bestand):

- Erster vollständiger Rasteraufbau (956 Kacheln): ca. 514 ms
- Suche mit 35 Treffern: ca. 3 ms; ohne Treffer: ca. 0,5 ms
- Zurücksetzen auf alle 956 Bücher: ca. 38–44 ms (Kacheln aus dem Cache)
- „Alle sichtbaren“ / „Aufheben“: ca. 8 ms
- Refresh mit 5 ausgewählten Büchern: ca. 33 ms
- Metadatenänderung an einem Buch: ca. 89 ms (nur diese Kachel wird neu gebaut)

Damit entfällt bei Filter- und Suchwechseln der wiederkehrende ~0,85-s-Neuaufbau;
nur der einmalige erste Aufbau bleibt im Bereich einer halben Sekunde.
