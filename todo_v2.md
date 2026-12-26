# epuby – Todos v2 (Ausbau nach v1.0.0)

Grundlage: Vergleich mit Calibre, Calibre-Web/CWA, Kavita/Komga, Magnitide/Shelfmark
sowie Reader-Fokus-Lösungen (Bookx, Koodo, Thorion) – Stand 26.12.2026, nach v1.0.0.
epuby ist im lokalen Single-User-Betrieb feature-complete; die Lücken liegen weniger
in den Grundfunktionen als in der Tiefe von Bibliotheks- und Reader-Funktionen.

Aufwand: **S** = klein · **M** = mittel · **L** = groß.

## Vergleichbare Lösungen (Referenz)

| Lösung | Schwerpunkt | Starke Funktionen, die epuby (noch) nicht hat |
|---|---|---|
| **Calibre** | Desktop-Power-Tool | Metadaten von Online-Quellen, Cover bearbeiten, Konvertierung, Geräteübertragung, Custom Columns, virtuelle Bibliotheken, Anmerkungen, Schreib-Abgleich |
| **Calibre-Web / CWA** | Web-Frontend | OPDS, Kobo-Sync, Benutzer/Rechte, Regale, Send-to-Kindle, Metadaten-Download, Konvertierung |
| **Kavita / Komga** | Self-hosted Reader-Server | Web-Reader, OPDS, Kobo-/KOReader-Sync, Mehrbenutzer, Lesestatistiken, Markierungen/Notizen, Smart Filter, Duplikatprüfung |
| **Magnitide / Shelfmark / Shelfmere** | Moderne lokale Calibre-Alternativen | Kaliber-DB direkt nutzbar, Query-Syntax, sehr große Bibliotheken, Metadaten-Fetch, Geräte-Sync, Highlights/Notizen, „Continue Reading“, Command Palette |
| **Bookx / Koodo / Thorium** | Fokus Reader | Lesezeichen, Highlights, Notizen, In-Book-Suche, Wörterbücher, PDF/CBZ, Statistiken |
| **Calibre-Zen, Dalibre** | Kalibrierte Alternativen | Übersichtliche UI, erweiterte Filter, Custom Fields, Geräte-/Format-Workflows |

## 1. Sehr naheliegende Quick Wins

- [ ] **Q1 · Alle DB-Felder bearbeitbar machen** (M) – Verlag, Erscheinungsdatum, Sprache, Beschreibung, Identifier/ISBN, Rating und `series_index` sind in DB bzw. Detailansicht vorhanden, aber nicht editierbar. Aktuell gehen nur Titel, Autor:innen, Serie und Tags.
- [ ] **Q2 · Papierkorb-Verwaltung in der UI** (M) – Gelöschte Bücher liegen sicher in `.trash/`, sind aber nur über das Dateisystem oder ein komplettes Restore zugänglich. Dialog „Papierkorb …“ mit Wiederherstellen, einzelnem endgültigen Löschen sowie Alter/Verbrauch.
- [ ] **Q3 · Lesestatus** (S–M) – „Ungelesen / lese ich / gelesen / will ich lesen“ plus „Weiterlesen“-Bereich. Die Leseposition ist bereits vorhanden; der Status wäre eine kleine additive DB-Erweiterung.
- [ ] **Q4 · Tags verwalten** (M) – Tags umbenennen, zusammenführen und als Filter nutzen. Für Autor:innen existiert das bereits, für Tags fehlt es komplett.

## 2. Große, aber sehr passende Erweiterungen

- [ ] **G1 · Erweiterte Filter und Sortierung** (L) – Tags, Serie, Verlag, Jahr, Rating, Lesestatus, zuletzt gelesen/geändert – mit Facettenzählern wie bei Autor/Sprache/Sammlung.
- [ ] **G2 · Gespeicherte Suchen / intelligente Sammlungen** (M–L) – z. B. „Ungelesen, deutsch, Science-Fiction“ oder „Serie X, Band als Nächstes“. Passt zu epubys DB-getriebener Architektur und ist wartungsärmer als manuelle Pflege.
- [ ] **G3 · Reader-Komfort** (L) – Lesezeichen, Highlights/Notizen (referenziert per Textstelle/CFI, ohne die EPUB-Datei zu ändern), In-Book-Suche und ein richtiges Inhaltsverzeichnis-Panel mit aktueller Position und Sprungmarken (ergänzend zur vorhandenen Kapitel-Dropdown).
- [ ] **G4 · Metadaten-Fetch mit Vorschau** (M–L) – Titel/Autor/ISBN über Open Library oder Google Books suchen, Ergebnisfelder einzeln auswählen und erst dann in die DB übernehmen. Offline-first, kein automatisches Überschreiben, keine EPUB-Änderung.
- [ ] **G5 · Export-Komfort** (M) – Namensschema/Templates wie `{author}/{series}/{title}`, Export-Metadaten als CSV/JSON, eventuell „Metadaten für Calibre exportieren“.
- [ ] **G6 · Import-Komfort** (M) – Drag & Drop, „Zuletzt verwendeten Ordner merken“, optional beobachteter Importordner (Watch Folder) und Import aus einer bestehenden Calibre-Bibliothek.

## Später / nur optional

- [ ] **O1 · OPDS-Katalog lokal** (L) – Für E-Reader-Apps wie KOReader; technisch passend, aber ein eigener Server-/Netzwerkbaustein und damit ein größerer Schritt weg von der reinen Desktop-App.
- [ ] **O2 · Kobo-/KOReader-Sync** (L) – Mächtig, aber komplex und an Geräte-Firmware/Protokolle gebunden.
- [ ] **O3 · Cover-Editor / eigene Cover** (M–L) – Beliebt bei Calibre-Nutzern, technisch ein neuer Cover-Cache; nur indirekter Konflikt mit der Regel „EPUB bleibt unverändert“.

## Bewusst nicht vorgeschlagen

- Listenansicht oder Auswahlmodus mit Checkboxen – im Projekt bereits bewusst verworfen.
- Cloud, Accounts, Mehrbenutzer, DRM-Entfernung, EPUB-Konvertierung und Metadaten-Schreibzugriff in die EPUBs – widerspricht den festgelegten Entscheidungen und epubys Fokus.

## Empfohlene Reihenfolge

1. **Q1 · Metadaten vollständig editieren** (Verlag, Datum, Sprache, Beschreibung, Identifier, Rating, `series_index`)
2. **Q2 · Papierkorb-Dialog** mit Wiederherstellen und endgültigem Löschen
3. **Q3 · Lesestatus + „Weiterlesen“**
4. **Q4 · Tag-Verwaltung und Tag-Filter**
5. **G3 · Reader: Lesezeichen, In-Book-Suche, TOC-Panel**
6. **G2 · Gespeicherte Suchen / intelligente Sammlungen**
7. **G4 · Metadaten-Fetch mit Vorschau**

Erster naheliegender OpenSpec-Change: **`edit-full-metadata`** (Q1) oder
**`trash-management`** (Q2) – beide klein bis mittel, sofort sichtbar und ohne
Konflikt mit den harten Architekturregeln.

## Leitplanken für die Umsetzung

- Metadaten liegen nur in der DB; EPUBs werden nicht verändert.
- Additive, idempotente DB-Migrationen für Alt-DBs und Backups.
- Core-/DB-Logik framework-frei (`epuby/core`, `epuby/db`), UI nur in `epuby/ui`.
- Jedes Feature mit Unit-Tests; `ruff check .` und `ruff format --check .` sauber.
