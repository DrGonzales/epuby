# epuby

Eine Desktop-App zur Verwaltung der eigenen EPUB-Sammlung: moderne Dark-Mode-Oberfläche
(Flet), SQLite mit Volltextsuche (FTS5), integrierter Lesemodus. Lokal, single-user,
keine Cloud.

## Screenshots

Die Bilder zeigen eine Demo-Bibliothek (keine echten Sammlungsdaten).

**Bibliothek** – Cover-Raster mit Volltextsuche und Filtern samt Trefferzahlen:

![Bibliothek mit Cover-Raster, Suche und Filtern](screenshots/epuby_verwaltung.jpg)

**Detailansicht** – Metadaten bearbeiten, Datei-Infos, Exportieren und Lesen:

![Detailansicht mit Metadaten-Formular und Datei-Infos](screenshots/epuby_detail.jpg)

**Lesemodus** – einstellbare Lesebreite, Schriftgröße und Leseschema; der Zen-Modus
blendet die Leisten aus und geht ins Vollbild:

![Lesemodus mit Kapitel-Navigation und Darstellungsreglern](screenshots/epuby_reader.jpg)

## Was macht es?

epuby bringt Ordnung in deine EPUB-Sammlung und lässt dich direkt darin lesen –
alles auf deinem eigenen Rechner, ohne Konto und ohne Cloud.

- **Deine Bücher auf einen Blick:** Die Sammlung erscheint als Cover-Raster
  mit Titel, Autor und Jahr. Ein Klick wählt ein Buch aus, ein Doppelklick
  öffnet die Detailansicht; oben rechts schaltest du zwischen hellem und
  dunklem Design um.
- **Schnell wiederfinden:** Tippe einen Begriff ein – gesucht wird in Titel,
  Autor, Verlag, Beschreibung und Tags (Schlagwörtern). Zusätzlich filterst du
  nach Sammlung, Autor oder Sprache und sortierst nach Titel, Autor oder Jahr.
  Die Filter zeigen jeweils, wie viele Bücher dazu passen.
- **Ordnung machen:** Titel, Autor, Serie und Tags lassen sich direkt bearbeiten –
  für ein einzelnes Buch oder für mehrere gleichzeitig im Gruppen-Dialog
  „Metadaten bearbeiten“. Mehrere Autor:innen trennst du mit einem Semikolon (so
  bleibt ein Komma im Namen erhalten, z. B. „Fanu, Sheridan le“). Im Gruppen-Edit
  werden Autor:innen standardmäßig ohne Dubletten hinzugefügt; bestehende
  Autor:innen ersetzt nur die ausdrücklich aktivierte Option „Bestehende
  Autor:innen ersetzen“ nach einer Warnung und zusätzlichen Bestätigung. Deine
  Änderungen werden nur in der Bibliothek gespeichert; die EPUB-Datei selbst
  bleibt unverändert.
- **Sammlungen anlegen:** Lege über die Toolbar-Schaltfläche
  „Sammlungen verwalten …“ benannte Sammlungen an, benenne sie um oder lösche
  sie. Ein Buch kann in mehreren Sammlungen liegen; beim Löschen einer Sammlung
  verschwinden nur die Zuordnungen, die Bücher und EPUB-Dateien bleiben. Über
  das Kontextmenü „Zu Sammlung hinzufügen …“ ordnest du ein einzelnes Buch oder
  die gesamte Auswahl zu bzw. entfernst die Zuordnung – der Dialog zeigt je
  Sammlung „alle zugeordnet“, „teilweise zugeordnet“ oder „nicht zugeordnet“.
  Fehlt eine passende Sammlung, legst du sie direkt im Dialog unter „Neue
  Sammlung“ mit „Anlegen & hinzufügen“ an; die betroffenen Bücher werden sofort
  zugeordnet und die Liste aktualisiert sich ohne erneutes Öffnen. Das
  Toolbar-Dropdown „Sammlung“ filtert mit Trefferzahlen und lässt sich mit
  Suche, Autor und Sprache kombinieren. Sammlungen sind eigene DB-Daten und
  keine Tags, Serien oder EPUB-Metadaten.
- **Autor:innen vereinheitlichen:** Über die Toolbar-Schaltfläche
  „Autor:innen-Namen vereinheitlichen …“ wählst du einen vorhandenen Namen. Die
  App schlägt erkannte Schreibweisen aus dem Bestand (z. B. „Kang, Han“ neben
  „Han Kang“ oder abweichende Groß-/Kleinschreibung) sowie die Umwandlung
  zwischen „Vorname Nachname“ und „Nachname, Vorname“ vor, zeigt eine Vorschau
  der betroffenen Buchtitel und benennt erst nach ausdrücklicher Bestätigung in
  der Datenbank um. Die EPUB-Dateien bleiben unverändert.
- **Direkt lesen:** Ein eingebauter Lesemodus zeigt den Buchtext mit
  Kapitel-Navigation. Schriftgröße, Textbreite und Farbe (Hell, Sepia, Dunkel)
  stellst du nach Geschmack ein; die App merkt sich pro Buch, wo du zuletzt
  gelesen hast. Der **Zen-Modus** blendet alle Leisten aus und geht ins Vollbild –
  verlassen kannst du ihn mit `Esc` oder der Schaltfläche oben rechts. Für das
  originale Buchlayout gibt es „Extern öffnen“.
- **Bücher hinzufügen:** Über „Importieren …“ wählst du einen Ordner mit EPUBs;
  die Bücher werden in deine Sammlung kopiert (die Originale bleiben, wo sie
  sind). Bereits vorhandene Bücher erkennt die App automatisch und überspringt
  sie. Ein Fortschrittsbalken zeigt den Stand, danach berichtet ein Dialog, was
  importiert, übersprungen oder fehlgeschlagen ist – auf Wunsch als speicherbare
  Liste.
- **Bücher weitergeben:** Einzelne oder mehrere Bücher exportierst du in einen
  Ordner deiner Wahl. Die Originale bleiben erhalten; wann du ein Buch zuletzt
  exportiert hast, steht in der Detailansicht.
- **Sicher löschen:** Gelöschte Bücher wandern in einen Papierkorb und lassen
  sich von dort wiederherstellen – es geht also nichts versehentlich verloren.
- **Aufräumen & warten:** Über „Wartung …“ in der AppBar prüfst du die
  Bibliothek ohne Änderungen auf Dateileichen und Abweichungen: verwaiste
  Cover, veraltete Reader-Caches, fehlende Cover, Papierkorb-Dateien sowie
  fehlende, unindizierte oder defekte EPUBs – jeweils mit Anzahl und Größe.
  Die sichere Standardauswahl entfernt verwaiste Cover und Reader-Caches,
  erzeugt fehlende Cover neu und gleicht DB und Archiv ab; Papierkorb leeren
  und defekte EPUBs verschieben sind aus und brauchen eine zusätzliche
  Bestätigung.
- **Sichern & wiederherstellen:** Mit einem Klick (oder per Kommandozeile)
  sicherst du deine ganze Bibliothek als ZIP-Datei und stellst sie bei Bedarf
  wieder her. Vor dem Wiederherstellen fragt die App zur Sicherheit nach.
- **Praktische Extras:** Ein Rechtsklick auf ein Buch öffnet ein Menü zum
  Exportieren, Löschen, Bearbeiten, Zuordnen zu Sammlungen oder für eine
  Internet-Suche nach Titel/Autor.
  Mehrere Bücher wählst du per `Strg+Klick` (einzeln umschalten) oder
  `Shift+Klick` (Bereich ab dem zuletzt angeklickten Buch in sichtbarer
  Reihenfolge); `Esc` oder „Aufheben“ in der Auswahl-Leiste hebt die Auswahl
  auf, sobald etwas ausgewählt ist. Ausgewählte Kacheln tragen eine farbige
  Umrandung; sobald etwas ausgewählt ist, erscheint unter der immer sichtbaren
  Toolbar die Auswahl-Leiste zum Exportieren, Bearbeiten und Löschen.

## Vergleich mit anderen Lösungen

Eine ausführliche Gegenüberstellung mit Calibre, Calibre-Web, Kavita/Komga,
Magnitide/Shelfmark und reinen Reader-Apps (inkl. Stärken und Lücken von epuby)
steht in [`VERGLEICH.md`](VERGLEICH.md).

## Installation

**Aktuelle Version: v1.0.0** – fertige Builds liegen unter
**[Releases](https://github.com/DrGonzales/epuby/releases/latest)** (neuestes
Release; jede Version ist an ihren Git-Tag gebunden, ohne Installer und
unsigniert – beim ersten Start ggf. eine Sicherheitswarnung des Systems
bestätigen):

| Download | Plattform |
|---|---|
| `epuby-vX.Y.Z-linux-x86_64` | Linux x86_64 (gebaut auf Ubuntu 22.04, GTK 3) |
| `epuby-vX.Y.Z-windows-x86_64.exe` | Windows 10/11 x64 |

`vX.Y.Z` ist der Tag des Releases (z. B. `epuby-v0.1.0-linux-x86_64`).

**Linux:**

```bash
chmod +x epuby-vX.Y.Z-linux-x86_64
./epuby-vX.Y.Z-linux-x86_64
```

Auf einem frischen System müssen ggf. GTK 3 und WebKit2GTK vorhanden sein
(Grafik-Bibliotheken, siehe `KONZEPT.md`).

**Windows:** `epuby-vX.Y.Z-windows-x86_64.exe` herunterladen und starten. Die Datei ist
nicht signiert – SmartScreen meldet „Unbekannter Herausgeber“ → „Weitere
Informationen“ → „Trotzdem ausführen“. Voraussetzung ist die WebView2-Runtime
(auf Windows 10/11 in der Regel vorinstalliert, sonst bei Microsoft nachinstallieren).

Beide Builds legen Daten und Konfiguration unter `~/epuby/` an (unter Windows
`%USERPROFILE%\epuby`, z. B. `C:\Users\<Name>\epuby`) – Details unter
[Konfiguration](#konfiguration) und [Datenablage](#datenablage).

## Wie wird es benutzt?

Aus dem Quellcode (für Entwicklung und eigene Builds):

Voraussetzungen: Python ≥ 3.10 (empfohlen: 3.12), Linux oder Windows.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .
epuby                            # startet die Desktop-App (alternativ: python epuby.py)
```

Beim **ersten Start**:

1. wird `~/epuby/config.toml` mit Defaults angelegt,
2. werden vorhandene Projektdaten (`data/`, `archive/` im Projektordner) einmalig
   nach `~/epuby` migriert (nur wenn das Ziel noch leer ist),
3. startet die App mit Archiv-Sync, Suche und Cover-Grid.

### Tastenkürzel

Die wichtigsten Aktionen sind auch per Tastatur erreichbar. `F1` oder der
Tastatur-Button in der AppBar öffnet in der Bibliothek und im Reader einen
Überblick über alle Kürzel; die Tooltips der Schaltflächen nennen ihr Kürzel
ebenfalls.

| Bereich | Kürzel | Aktion |
|---|---|---|
| Bibliothek | `Strg+F` | Suche fokussieren |
| Bibliothek | `Strg+I` | Importieren … |
| Bibliothek | `Strg+A` | Alle sichtbaren Bücher auswählen |
| Bibliothek | `Esc` | Auswahl aufheben |
| Bibliothek | `Strg+E` | Auswahl exportieren … |
| Bibliothek | `Entf` / `Backspace` | Auswahl löschen (mit Rückfrage) |
| Bibliothek | `Enter` | Detail öffnen (genau ein Buch ausgewählt) |
| Detail-Dialog | `Strg+S` | Metadaten speichern |
| Reader | `Bild auf` / `Pfeil hoch` | Vorherige Seite (auch über Kapitelgrenzen) |
| Reader | `Bild ab` / `Leertaste` / `Pfeil runter` | Nächste Seite (auch über Kapitelgrenzen) |
| Reader | `Alt+Links` / `Alt+Rechts` | Vorheriges / nächstes Kapitel |
| Reader | `F11` / `Esc` | Zen-Modus ein- bzw. aus- |
| Reader | `Strg+Plus` / `Strg+Minus` | Schrift größer / kleiner |
| Reader | `Strg+Links` / `Strg+Rechts` | Lesebreite schmaler / breiter |
| Reader | `Strg+1` / `Strg+2` / `Strg+3` | Farbschema Hell / Sepia / Dunkel |
| Reader | `Alt+Hoch` / `Alt+Runter` | Temperatur wärmer / kälter |
| Bibliothek, Reader | `F1` | Tastenkürzel-Überblick öffnen |
| Dialoge | `Esc` | Obersten modalen Dialog schließen (Import-Fortschritt ausgenommen) |

Solange ein modaler Dialog offen ist, lösen die Kürzel nicht aus (dialogeigene
Kürzel wie `Strg+S` im Detail-Dialog ausgenommen); `Esc` schließt den obersten
Dialog wie „Abbrechen“/„Schließen“ – verschachtelte Rückfragen zuerst, der
Import-Fortschritt bleibt geöffnet. Bei fokussiertem Suchfeld
bleibt die Texteingabe unangetastet – nur `Strg+F` und `F1` wirken. Im Reader
blättern `Bild auf/ab`, `Leertaste` und die Pfeiltasten hoch/runter eine Seite
(über Kapitelgrenzen hinweg); Mausrad/Touch scrollen nativ und schnappen auf
die nächste Seitenkante.

### Konfiguration

Reihenfolge der Konfigdatei: `EPUBY_CONFIG` (Umgebungsvariable) →
`epuby.toml` im Projektordner (portabler Modus) → `~/epuby/config.toml` (Default).

```toml
[paths]
db = "~/epuby/db"            # library.db, covers/, reader-Cache
archive = "~/epuby/archive"  # EPUB-Sammlung (Quelle der Wahrheit)
export = "~/epuby/export"    # Default-Ziel für Exporte
```

Relative Pfade gelten relativ zur Konfigdatei, `~` wird expandiert.
**Portabel** (alles im Projektordner, z. B. auf einem USB-Stick): eine `epuby.toml`
neben die App legen und relative Pfade setzen (`db = "data"`, `archive = "archive"`,
`export = "export"`).

### Datenablage

| Ort | Inhalt |
|---|---|
| `~/epuby/db/library.db` | Metadaten, FTS5-Index, Einstellungen |
| `~/epuby/db/covers/` | Cover-Cache (aus den EPUBs extrahiert) |
| `~/epuby/db/reader/` | Entpackte EPUBs für den Lesemodus |
| `~/epuby/archive/` | EPUB-Dateien („Titel - Autor.epub“) |
| `~/epuby/archive/.trash/` | Papierkorb (gelöschte Bücher, wiederherstellbar) |
| `~/epuby/export/` | Default-Ziel für Exporte |

### Backup & Restore

Die AppBar hat ein Sicherungsmenü. **Sicherung erstellen** schreibt ein ZIP mit
einer konsistenten Datenbank (SQLite-Backup-API, WAL-sicher), `covers/`, dem
Archiv und einer Referenz der Konfiguration. Nicht enthalten sind der
Reader-Cache (wird neu erzeugt) und `.trash/` (wird beim Restore des lokalen
Papierkorbs erhalten). **Sicherung wiederherstellen** prüft das Manifest und die
Datenbank, fragt nach und ersetzt DB, Cover und Archiv; die lokale
Konfiguration bleibt unverändert, die Bibliothek wird ohne Neustart neu geladen.

Ohne GUI geht das auch:

```bash
epuby -backup ~/epuby/backup.zip           # vorhandene Datei nur mit --force
epuby -restore ~/epuby/backup.zip          # App vorher schließen
```

Die Sicherung lässt sich gefahrlos bei laufender App erstellen; für den
Restore per CLI muss die App beendet sein (Windows-Dateisperren).

### Wartung

Die AppBar-Schaltfläche „Wartung …“ prüft zuerst ohne Dateiänderung die
Bibliothek und zeigt eine Vorschau:

| Kategorie | Inhalt |
|---|---|
| Verwaiste Cover | Dateien unter `covers/`, auf die kein Datenbankeintrag mehr verweist |
| Veraltete Reader-Caches | Ordner unter `reader/`, deren Schlüssel zu keiner Archiv-EPUB passt |
| Fehlende Cover | Bücher, deren referenzierte Cover-Datei fehlt |
| Abgleich | fehlende Archivdateien und unindizierte EPUBs; Details mit Titel bzw. Dateiname |
| Papierkorb | Dateien unter `.trash/` inklusive Anzahl der EPUBs |
| Defekte EPUBs | nicht indexierbare Archiv-EPUBs samt Grund |

Jede Kategorie zeigt Anzahl und Größe und ist per Checkbox wählbar; fehlen
Einträge, ist sie deaktiviert. Standardmäßig ausgewählt sind das Entfernen
verwaister Cover, das Entfernen veralteter Reader-Caches, das Neuerzeugen
fehlender Cover und der Abgleich zwischen Datenbank und Archiv. **Papierkorb
endgültig leeren** und **defekte EPUBs in den Papierkorb verschieben** sind
standardmäßig aus und verlangen vor der Ausführung eine zusätzliche
Bestätigung. Das Leeren des Papierkorbs ist endgültig – die Dateien sind danach
nicht wiederherstellbar; der Ordner `.trash/` bleibt bestehen. Defekte EPUBs
werden nie direkt gelöscht, sondern kollisionssicher in `.trash/` verschoben und
ihr DB-Eintrag wird entfernt. Der Abgleich entspricht dem Sync beim Start:
fehlende Archivdateien verschwinden aus der DB, neue oder geänderte EPUBs
werden eingelesen; defekte Dateien werden dabei nur gemeldet.

Nach dem Lauf zeigt derselbe Dialog einen Bericht mit Anzahl und freigegebenen
Bytes je Kategorie sowie Fehlern einzelner Einträge; die übrigen Einträge
werden trotzdem bearbeitet. Die Wartung ändert keine EPUB-Inhalte, Exporte oder
Backup-Dateien, arbeitet nur innerhalb der konfigurierten Ordner und folgt
keinen Symlinks. Beim App-Start sowie durch Löschen und Sync wird der
Papierkorb nie automatisch geleert. Während einer laufenden Datenoperation
(Import, Sicherung/Wiederherstellung, Wartung) lehnt die App einen parallelen
Start ab.

## Wie kann es geklont und selbst gebaut werden?

```bash
git clone <repo-url> epuby
cd epuby
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"          # inkl. ruff (Lint/Format)

python -m unittest discover -s tests   # Tests (383)
ruff check .                     # Lint
ruff format --check .            # Format-Check

epuby                            # App starten
```

- Die Kernlogik (`epuby/core`, `epuby/db`) ist framework-unabhängig und nur mit
  Standardbibliothek + `markdownify`/`beautifulsoup4` gebaut; die UI liegt in `epuby/ui`.
- Tests laufen ohne Fenster (headless), UI-Module werden per Smoke-Test geprüft.
- **Packaging als Single-Binary** (Meilenstein M5, erledigt): PyInstaller via
  `scripts/build_desktop.py` (durch `flet pack`), gebaut für Linux und Windows in
  der GitHub-Release-Pipeline. Daten liegen bewusst außerhalb der Binary
  (`~/epuby` bzw. portabel per Konfig).

### Version-Bump-Prozess

Releases entstehen **nur über Tags**; Pushes auf `main` lösen nur die CI aus.
Für eine neue Version:

1. `version` in `pyproject.toml` erhöhen und die Zeile „Aktuelle Version“ oben
   im README anpassen.
2. Commit (`chore: Version vX.Y.Z`) – Tests und Lint laufen lassen.
3. Tag setzen und pushen:

   ```bash
   git tag vX.Y.Z
   git push origin main --tags
   ```

4. Der Workflow „Release“ prüft `Tag == pyproject.version`, baut Linux und
   Windows und veröffentlicht das Release mit versionierten Assets, Tag-Info
   und Changelog. Bei Abweichung bricht er **vor** dem Build ab.

### Manuelle GUI-Prüfung

Headless laufen nur Logik- und Import-Tests; diese Punkte nach UI-Änderungen
einmal mit `epuby` prüfen:

1. **Auswahl:** Toolbar bleibt immer sichtbar, die Auswahl-Leiste erscheint erst
   mit der ersten Auswahl darunter. Einfachklick auf eine Kachel wählt nur
   dieses Buch aus (Umrandung, „1 ausgewählt“); `Strg+Klick` schaltet weitere
   Bücher einzeln hinzu/weg, `Shift+Klick` wählt den Bereich ab dem zuletzt
   angeklickten Buch in sichtbarer Reihenfolge; ändern Suche oder Filter die
   Anzahl der angezeigten Bücher, werden Auswahl und Anker verworfen (sonst
   bleiben sie erhalten). „Aufheben“ oder `Esc` leert die Auswahl und blendet
   die Leiste aus.
   Es gibt keinen Auswahl-Modus, keine Checkboxen, keinen Ansichts-Umschalter
   und keine Listenansicht; Toolbar und übrige Kacheln bleiben dabei stehen,
   ohne Flackern oder Layoutsprung.
2. **Doppelklick & Rechtsklick:** Zwei schnelle Klicks auf dasselbe Buch öffnen
   den Detail-Editor (ohne spürbare Verzögerung des Einzelklicks); schnelle
   Klicks auf verschiedene Bücher bleiben Einzelklicks, ebenso `Strg`-/`Shift`-
   Klick. Rechtsklick öffnet das Kontextmenü an der Zeigerposition und ändert
   die Auswahl nie. Nach Fokussieren des Suchfelds oder Öffnen/Schließen eines
   Dialogs/Readers ist der Modifier-Zustand zurückgesetzt; Loslassen von
   `Strg`/`Shift` wird korrekt erkannt.
3. **Massen-Export:** mehrere Bücher wählen → Leiste „Exportieren …“ → Zielordner;
   Kopien liegen dort, die Originale im Archiv sind unverändert, der Snack nennt
   die Anzahl. In der Detailansicht steht „Zuletzt exportiert“.
4. **Gruppen-Edit:** Auswahl → „Bearbeiten“ → „Metadaten bearbeiten“: nur Tags
   ausfüllen → alle Bücher tragen die Tags, Serie und Autor:innen bleiben
   unverändert; Suche nach einem Tag findet sie. Autor:innen im Feld
   „Autor:innen, mit Semikolon getrennt“ werden standardmäßig ohne Dubletten
   hinzugefügt; die Checkbox „Bestehende Autor:innen ersetzen“ zeigt einen roten
   Hinweis und „Übernehmen“ fragt vor dem Ersetzen nach („Abbrechen“ lässt alles
   unverändert).
5. **Kontextmenü:** Rechtsklick auf eine Kachel ohne Auswahl → Menü;
   „Internet-Suche: Titel“ öffnet den Browser; Rechtsklick auf ein ausgewähltes
   Buch → Menü öffnet sich an der Zeigerposition, die Auswahl bleibt unverändert;
   „Löschen …“ nennt die Anzahl der Auswahl, „Metadaten bearbeiten …“ öffnet bei
   mehreren ausgewählten Büchern den Gruppen-Dialog (bei genau einem die
   Detailansicht). Die Menüaktionen beziehen sich beim Klick auf den aktuellen
   Auswahlstand; Kacheln aktualisieren nur ihre Umrandung, ohne Neuaufbau.
6. **Mehrfach-Löschen:** bestätigen → Bücher verschwinden, Dateien liegen in
   `~/epuby/archive/.trash/`; „Abbrechen“ lässt alles unverändert.
7. **Detailansicht:** „Zuletzt exportiert“ zeigt Datum/Uhrzeit bzw. „–“;
   Einzel-Export aktualisiert den Wert sofort.
8. **Filter-Zähler:** Autor-/Sprach-/Sammlungs-Dropdown zeigen „Wert (n)“, „Alle
   (n)“ die Gesamtzahl; Suche oder die jeweils anderen Filter verändern die
   Zahlen; ein gewählter Wert bleibt bei 0 Treffern als „Wert (0)“ ausgewählt.
9. **Import:** „Importieren …“ in der AppBar → Quellordner mit EPUBs wählen →
   Fortschrittsbalken läuft, Bücher erscheinen, Quelle bleibt unverändert; eine
   inhaltsgleiche Kopie wird als Dublette übersprungen, eine defekte Datei als
   fehlgeschlagen gemeldet. Der Ergebnisdialog listet alles mit Grund;
   „Protokoll speichern …“ schreibt eine CSV in den Export-Ordner.
10. **Backup & Restore:** Sicherungsmenü → „Sicherung erstellen …“ → ZIP wählen;
    Snack nennt Bücher/EPUBs/Größe. Danach „Sicherung wiederherstellen …“ →
    gleiche ZIP wählen → Bestätigung → Bibliothek wird neu geladen; Datei in
    `.trash/` und lokale `config.toml` bleiben erhalten.
11. **Tastenkürzel:** `F1` oder der Tastatur-Button in der AppBar öffnet in
    Bibliothek und Reader „Tastenkürzel“, `Esc` oder „Schließen“ schließt den
    Dialog. In der Bibliothek fokussiert
    `Strg+F` die Suche, `Strg+A` wählt direkt alle sichtbaren Bücher aus (ohne
    Modus), `Esc` hebt die Auswahl auf, `Strg+I` öffnet den Import; `Strg+E`
    und `Entf` wirken nur mit Auswahl
    (Löschen mit Rückfrage), `Enter` öffnet das Detail nur bei genau einem
    ausgewählten Buch. `Strg+Shift+A` und `Strg+Shift+L` sind wirkungslos. Im Detail speichert
    `Strg+S` (bei offener Lösch-Rückfrage wirkungslos). Im Reader blättern
    `Bild auf/ab`, `Leertaste`, `Pfeil hoch/runter` die Seite, `Alt+Links/Rechts`
    wechseln das Kapitel, `F11`/`Esc` schalten Zen, `Strg+Plus/Minus`
    ändern die Schrift, `Strg+Links/Rechts` die Breite, `Strg+1/2/3` das Schema
    und `Alt+Hoch/Runter` die Temperatur. Tippen im Suchfeld löst keine Kürzel
    aus; offene Dialoge blockieren sie. `Esc` schließt den obersten offenen
    Dialog (z. B. erst die Lösch-Rückfrage, dann das Detail) und stellt danach
    die Bibliothekskürzel wieder her; der Import-Fortschritt bleibt bei `Esc`
    geöffnet, eine Snackbar allein blockiert `Esc` nicht.
12. **Autor:innen vereinheitlichen:** Toolbar-Schaltfläche „Autor:innen-Namen
    vereinheitlichen …“ → „Bisheriger Name“ und „Zielname / Variante“ wählen; die
    Vorschau listet die betroffenen Titel; „Umbenennen“ fragt mit Anzahl und
    „Alt“ → „Neu“ nach. Danach ist der alte Name aus dem Autorfilter verschwunden
    und der neue gewählt; die EPUB-Dateien sind unverändert.
13. **Reader-Startfarbschema:** Ohne gespeichertes `reader.scheme` (z. B. nach
    frischer DB) öffnet sich der Reader im Theme der Verwaltung: bei dunklem
    App-Theme im Leseschema „Dunkel“, nach Umschalten auf Hell im Schema „Hell“;
    ein einmal gewähltes Leseschema bleibt beim nächsten Öffnen erhalten und ein
    Wechsel des Leseschemas ändert das App-Theme nicht.
14. **Fenstergröße:** Fenster auf z. B. 1400×900 ziehen, App beenden und neu
    starten → die App öffnet sich wieder in dieser Größe; kleiner als 960×620
    lässt sich das Fenster nicht ziehen. Wird die App im Zen-/Vollbildmodus
    beendet, bleibt die zuletzt gesetzte normale Größe erhalten.
15. **Sammlungen verwalten:** Toolbar-Schaltfläche „Sammlungen verwalten …“ →
    leeren/doppelten Namen (inkl. Groß-/Kleinschreibung und Umlaute) prüfen,
    Sammlung anlegen, umbenennen, Zuordnungen behalten; Löschen fragt nach und
    nennt „nur Zuordnungen, keine Bücher“ – nach Bestätigung bleiben alle
    Bücher und EPUB-Dateien erhalten. `Esc` schließt zuerst eine offene
    Rückfrage/Umbenennung, danach den Verwaltungsdialog.
16. **Zu Sammlung hinzufügen …:** Rechtsklick auf ein Buch → Dialog zeigt je
    Sammlung „alle zugeordnet“/„teilweise zugeordnet“/„nicht zugeordnet“ samt
    Anzahl; „Hinzufügen“/„Entfernen“ wirken auf das Einzelbuch bzw. die gesamte
    Auswahl, ohne die Auswahl zu verändern. Über „Neue Sammlung“ +
    „Anlegen & hinzufügen“ entsteht eine neue Sammlung direkt aus dem Dialog
    und ist den betroffenen Büchern sofort zugeordnet; leere/doppelte Namen
    zeigen eine Inline-Fehlermeldung, die Liste aktualisiert sich ohne
    erneutes Öffnen. Ohne Sammlungen erscheint der Hinweis auf „Sammlungen
    verwalten …“. In der Detailansicht steht „Sammlungen“ schreibgeschützt
    (kommagetrennt bzw. „–“).
17. **Sammlungsfilter & Mindestbreite:** Dropdown „Sammlung“ zeigt „Alle (n)“
    und „Name (n)“, kombiniert mit Suche/Autor/Sprache; Zähler folgen den
    anderen Filtern, die gewählte Sammlung bleibt bei 0 ausgewählt. Umbenennen
    der aktiven Sammlung behält den Filter, Löschen schaltet auf „Alle“ zurück;
    Änderungen an Zuordnungen aktualisieren Zähler und Raster sofort. Bei
    960×620 px bleiben Toolbar und Dialoge bedienbar (kompakte Filterbreiten,
    Suchfeld flexibel).
18. **Großer Bestand (ca. 1.000 Bücher):** Suche tippen und wieder leeren,
    Filter/Sortierung wechseln und „Alle sichtbaren“/„Aufheben“ nutzen – die
    Ansicht reagiert ohne spürbare Pause; unveränderte Kacheln und
    Kontextmenüs werden wiederverwendet, nur geänderte Bücher neu aufgebaut.
    Nach einer Metadatenänderung erscheint nur die betroffene Kachel neu;
    Auswahl und Umrandung bleiben erhalten.
19. **Seitenblättern im Reader:** Mehrkapitel-EPUB mit Bildern/Überschriften
    öffnen → die Werkzeugleiste zeigt „Seite n von m“; `Bild ab`, `Leertaste`,
    `Pfeil runter`, die Schaltfläche rechts neben der Kapitelwahl und die
    schmale rechte Klick-Zone blättern eine Seite, `Bild auf`, `Pfeil hoch` und
    die linke Zone zurück – auch über Kapitelgrenzen hinweg, an Buchanfang und
    -ende ohne Fehler stehen bleibend. Textauswahl und interne Links in der
    Mitte funktionieren weiterhin. Mausrad/Touch schnappt auf die nächste
    Seitenkante; Fenstergröße, Schrift (`Strg+Plus/Minus`) und Lesebreite
    (`Strg+Links/Rechts`) berechnen den Umbruch neu und halten die Seite
    lesbar. Schließen und erneutes Öffnen stellt Kapitel und Seite wieder her;
    im Zen-Modus (`F11`) blättern und die Klick-Zonen funktionieren ebenfalls.
20. **Wartung:** AppBar „Wartung …“ → Ladeanzeige, dann Vorschau. Sind
    Dateileichen vorhanden, zeigt der Dialog die Kategorien mit Anzahl/Größe,
    Details bei fehlenden Archivdateien/Defekten und standardmäßig deaktivierte
    Checkboxen für Papierkorb und defekte EPUBs; „Abbrechen“ verändert nichts.
    „Ausführen“ mit Standardauswahl entfernt nur verwaiste Cover und alte
    Reader-Caches, erzeugt fehlende Cover neu und lässt `.trash/` sowie defekte
    EPUBs unverändert; der Bericht nennt Zähler, Bytes und ggf. Fehler. Ein
    zweiter Aufruf zeigt nur noch nicht ausgewählte Einträge bzw. meldet „in
    Ordnung“. Papierkorb-Leerung oder defekte EPUBs auswählen → zusätzlich
    „Wartung bestätigen“ mit roter Warnung; „Abbrechen“ lässt alles unverändert,
    „Fortfahren“ leert den Papierkorb endgültig (`.trash/` bleibt) bzw.
    verschiebt defekte EPUBs kollisionssicher dorthin und entfernt ihren
    DB-Eintrag. Während des Laufs lässt sich der Dialog nicht per `Esc`
    schließen, und ein Doppelklick startet keinen zweiten Lauf.

### Build-&-Release-Checkliste

Was headless nicht prüfbar ist, einmal pro Release (vor dem Tag) mit dem
gebauten Binary durchgehen – Linux und Windows:

- [ ] **Start auf jungfräulichem System:** Build ohne Python/venv starten
  (Linux: `chmod +x`, GTK 3 vorhanden; Windows: SmartScreen-Warnung bestätigen,
  WebView2-Runtime). Splashscreen erscheint, Bibliothek lädt.
- [ ] **Pfade mit Umlauten/Leerzeichen:** Archiv, Export-Ziel und Konfig-Ordner
  z. B. „Bücher Sammlung“ – Import, Export, Suche und Cover funktionieren.
- [ ] **Konfig-Pfade:** Default `~/epuby/config.toml`, portabel per `epuby.toml`
  neben der App und `EPUBY_CONFIG` – die App findet DB/Archiv jeweils korrekt.
- [ ] **Import-/Export-Dialoge:** Ordnerauswahl öffnet; Import mit Fortschritt
  und Ergebnisdialog; Export (Einzel + Masse) legt Kopien an, Quelle bleibt
  unverändert.
- [ ] **Externes Öffnen:** „Extern öffnen“ im Reader startet den
  plattformüblichen Standard-Reader.
- [ ] **Vollbild/Zen:** Zen-Modus im Reader schaltet ins Vollbild; `Esc` und die
  schwebende Schaltfläche stellen Leisten und vorherigen Fensterzustand wieder
  her.
- [ ] **Lange Dateinamen:** Buch mit sehr langem Titel/Autor importieren und
  exportieren – Namensschema und Kollisionsnummerierung greifen, kein Absturz.

Befunde in `todos.md` festhalten: kleine Fixes direkt mit eigenem Commit +
Tests, größere als eigenes Todo/Change.

### Entwicklungs-Workflow (OpenSpec)

Spec-getriebene Entwicklung mit [OpenSpec](https://openspec.dev) (CLI ≥ 2.4,
`npm install -g @fission-ai/openspec`):

- `openspec/specs/` – Baseline-Specs des Ist-Zustands (16 Fähigkeiten, z. B.
  `library-sync`, `export`, `reader`, `release`, `ci`, `keyboard-shortcuts`,
  `window-state`, `maintenance`); Anforderungen mit WHEN/THEN-Szenarien.
- `openspec/changes/` – geplante Änderungen als Proposal + Spec-Deltas + Design +
  Tasks; fertig implementierte Changes werden archiviert und mergen ihre Deltas
  in die Specs.
- `openspec/config.yaml` – Projektkontext und Regeln für die Artefakte.
- Skills in `.agents/skills/` (OpenCode): `/openspec-propose`,
  `/openspec-apply-change`, `/openspec-archive-change` u. a.
- Nützlich: `openspec view` (Dashboard), `openspec list`, `openspec validate --all`.

Alle bisherigen Changes sind implementiert und archiviert (u. a. Mehrfachauswahl/Massen-Export, Facetten-Zähler, Ordnerimport, Reader-Komfort/Zen, Sprachgruppierung, Autor:innen-Verwaltung, Tag-Releases, Tastenkürzel, Feedback & Stabilität, Sammlungen, Seitenblättern, Wartung); die Deltas sind in den Baseline-Specs (16 Fähigkeiten).

### Commit-Konvention (Git)

Es werden [Conventional Commits](https://www.conventionalcommits.org) verwendet:
`<typ>(<scope>): <Beschreibung>` (Imperativ, ≤ 72 Zeichen).

- Typen: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `perf`, `build`, `ci`
- Scopes optional, z. B. `core`, `db`, `ui`, `reader`, `config`, `openspec`
- Breaking Changes: `feat!:` oder `BREAKING CHANGE:`-Footer
- Ein Commit pro abgeschlossener Task-Gruppe; Tests + ruff laufen vor jedem Commit
- Beispiele: `feat(ui): Mehrfachauswahl mit Auswahl-Leiste`,
  `fix(core): Archiv-Ordner bei Bedarf anlegen`

Persönliche Bibliotheksdaten (`archive/`, `data/`) sind
per `.gitignore` ausgeschlossen.

### Projektstruktur

```
epuby/
├── epuby/
│   ├── core/        # epub.py (Metadaten/Cover), library.py (Sync/Export/Löschen),
│   │                # authors.py (Autor:innen-Logik), naming.py, reader.py, config.py
│   ├── db/          # schema.sql, repository.py (SQLite + FTS5)
│   └── ui/          # app.py, context.py, shortcuts.py, theme.py
│       ├── views/   # library (Raster), detail, reader
│       └── components/  # about, author_rename, books, context_menu, shortcuts, splash
├── epuby.py         # App-Starter (python epuby.py)
├── tests/           # unittest (core, db, config, ui-smoke)
├── resources/       # Jahreszeiten-Bilder (Splashscreen) + Anwendungs-Icon (icon.png/icon.ico)
├── ARCHITEKTUR.md   # Architekturübersicht mit Mermaid-Diagrammen
└── KONZEPT.md       # Anforderungen, Framework-/DB-Prüfung, Roadmap, Stand
```

### Tech-Stack

[Flet](https://flet.dev) 1.1.4 (Material 3, Dark Mode) · SQLite/FTS5 (`sqlite3`) ·
`markdownify` + `BeautifulSoup` für den Lesemodus · `ruff` für Lint/Format.
