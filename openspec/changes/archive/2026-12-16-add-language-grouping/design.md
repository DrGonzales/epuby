# Design

## Context

Siehe `proposal.md` (Why). Der Sprachfilter läuft heute über
`Repository.language_counts`, `_where` und `count_matching`; die Rohwerte stammen
unverändert aus dem EPUB (`dc:language`, erstes Element) und bleiben in der DB
gespeichert. Die UI hält den gewählten Filterwert in
`LibraryView.state["language"]` und übergibt ihn unverändert an das Repository.

## Goals / Non-Goals

**Goals:**

- Eine zentrale, framework-freie Abbildung Rohwert → kanonischer Sprachcode.
- Zähler, Filter und „Alle“-Zahl arbeiten konsistent auf der Gruppe.
- Keine Schema-, Import- oder Datenänderung.

**Non-Goals:**

- Keine Änderung der Karten- oder Detailanzeige (`Book.language` bleibt roh).
- Keine Persistenz eines kanonischen Werts und keine Migration.
- Keine vollständige ISO-639-Abdeckung; die Tabelle ist erweiterbar.

## Decisions

### 1. SQL-Funktion `language_code` auf der Verbindung

`Repository.__init__` registriert nach `sqlite3.connect` eine deterministische
Funktion `language_code(text)` (Python-Implementierung aus
`epuby/core/languages.py`). `_where` nutzt
`language_code(b.language) = ?`, `language_counts` gruppiert über
`language_code(b.language)`.

*Warum:* Eine Stelle für Liste, Zähler und `count_matching`, inklusive des
LIKE-Fallbacks; kein zweiter Codepfad, keine Vorab-Abfrage von Rohwerten.

*Alternativen:*

- **Aggregation in Python:** Zähler ließen sich in Python gruppieren, der Filter
  bräuchte aber eine Liste der Rohwerte (`IN (…)`) – zwei Codepfade und
  zusätzliche Abfragen.
- **Normalisierte DB-Spalte:** erfordert Migration und widerspricht der
  Entscheidung „nur in der App“.

*Kosten:* Die Funktion läuft pro Zeile und verhindert die Nutzung eines Index auf
`language`; bei der erwarteten Bibliotheksgröße (hunderte bis wenige tausend
Bücher) ist das vernachlässigbar.

### 2. Kanonischer Code: Primärtag groß, 639-2 auf 639-1

`epuby/core/languages.py` bietet `canonical_language(raw: str) -> str`:

1. `strip`, leer → `""`.
2. Am ersten `-`, `_` oder `/` abschneiden (Subtag bleibt unberücksichtigt).
3. Kleinschreibung; 2-Buchstaben-Code → Großbuchstaben.
4. 3-Buchstaben-Code über eine Tabelle (ISO 639-2/B und /T) auf den
   2-Buchstaben-Code abbilden; unbekannt → Großbuchstaben des Primärtags.
5. Nicht-alphabetische Codes bleiben als Großbuchstaben erhalten.

Beispiele: `de`, `de-DE`, `de_DE`, `DE`, `deu`, `ger` → `DE`; `en-US`, `eng` →
`EN`; `xyz` → `XYZ`. Die Tabelle deckt die üblichen Sprachen ab (u. a. deu/ger,
eng, fra/fre, ita, spa, nld/dut, por, rus, pol, swe, dan, nor, fin, ces/cze,
slk/slo, hun, ell/gre, tur, jpn, zho/chi, kor, ara, heb, hin, lat) und ist
gefahrlos erweiterbar.

### 3. Filtereingabe ebenfalls kanonisieren

`_where` normalisiert den übergebenen Filterwert mit derselben Funktion, bevor er
gebunden wird. Dadurch funktionieren sowohl UI-Werte (`DE`) als auch direkte
Repository-Aufrufe mit Rohwerten (`de`, `deu`) – bestehende Tests und künftige
Aufrufer bleiben kompatibel.

### 4. Anzeige nur im Dropdown

Die UI erhält aus `language_counts` bereits kanonische Werte und zeigt sie als
`DE (n)`; die Auswahl wird unverändert als Filterwert gespeichert. Karten und
Detailansicht bleiben roh, bis eine eigene Entscheidung das ändert.

## Risks / Trade-offs

- **Pro-Zeile-Funktion bei großen Bibliotheken** → bei Bedarf später auf eine
  materialisierte Spalte umstellen; aktuell bewusst einfach gehalten.
- **Unbekannte 3-Buchstaben-Codes** erscheinen groß (`XYZ`) statt leer → sichtbar,
  aber nicht falsch; Tabelle kann nachgezogen werden.
- **Kanonische Schlüssel in `language_counts`** ändern die Rückgabe bestehender
  Aufrufer → Tests und UI werden im selben Change angepasst.
- **SQL-Funktion nur auf dieser Verbindung** → Registrierung erfolgt zentral im
  `Repository`-Konstruktor; Backup/Restore kopiert nur Dateien und ist nicht
  betroffen.

## Migration Plan

Keine Datenmigration. Rollback = Revert des Changes; Rohwerte in der DB bleiben
unverändert.
