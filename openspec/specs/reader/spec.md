# reader Specification

## Purpose

Nutzer können EPUBs direkt in der App lesen – mit Kapitel-Navigation und
anpassbarer Schrift; für Original-Layout gibt es den externen Reader als Fallback.

## Requirements

### Requirement: Kapitel in Lesereihenfolge
Der Reader SHALL die Kapitel entlang der EPUB-Spine anzeigen und Titel aus dem
Inhaltsverzeichnis übernehmen (EPUB3-Nav-Dokument, EPUB2-NCX); Kapitel ohne
TOC-Eintrag heißen „Kapitel N“.

#### Scenario: Navigation per Dropdown und Buttons
- **WHEN** der Nutzer ein Kapitel wählt oder vor/zurück klickt
- **THEN** wird das Kapitel angezeigt, oben gescrollt, und die Buttons sind an den Grenzen deaktiviert

### Requirement: Markdown-Rendering mit Bildern
Kapitel SHALL als Markdown gerendert werden (selektierbar, Schriftgröße 12–28 px
anpassbar); lokale Bilder werden auf Asset-Pfade umgeschrieben, Skripte/Styles
entfernt.

#### Scenario: Schriftgröße ändern
- **WHEN** der Nutzer +/− klickt
- **THEN** ändert sich die Schriftgröße innerhalb der Grenzen und die Anzeige aktualisiert sich

### Requirement: Interne Links
Interne Verweise (z. B. aus dem Inhaltsverzeichnis) SHALL auf das passende Kapitel
springen; externe http(s)-Links werden nicht intern aufgelöst.

#### Scenario: TOC-Link im Text
- **WHEN** der Nutzer einen internen Link auf ein anderes Kapitel klickt
- **THEN** springt der Reader zu diesem Kapitel

### Requirement: Extraktion sicher und gecacht
Das EPUB SHALL einmalig nach `<datenordner>/reader/<key>/` extrahiert werden
(Key aus Name + Größe + mtime); Zip-Slip-Pfade werden übersprungen. Markdown wird
pro Kapitel lazy konvertiert und gecacht.

#### Scenario: Geänderte Datei
- **WHEN** sich Größe oder mtime der EPUB ändern
- **THEN** wird neu extrahiert und der Reader zeigt den neuen Inhalt

### Requirement: Externer Fallback
Der Reader SHALL „Extern öffnen“ anbieten (plattformüblicher Standard-Reader),
damit das volles Original-Layout verfügbar bleibt.

#### Scenario: Kochbuch mit Tabellen
- **WHEN** das Markdown-Rendering nicht ausreicht und der Nutzer „Extern öffnen“ wählt
- **THEN** öffnet sich das EPUB im externen Reader

### Requirement: Eigene Leseansicht
Der Reader SHALL eine eigene, vollflächige Ansicht im Hauptfenster sein statt eines
modalen Dialogs. Eine sichtbare Zurück-Aktion führt zur Bibliothek; der Wechsel
Bibliothek → Reader → Bibliothek SHALL ohne Neustart möglich sein.

#### Scenario: Reader öffnen und zurückkehren
- **WHEN** der Nutzer ein Buch öffnet und später zurück zur Bibliothek geht
- **THEN** ersetzt die Leseansicht die Bibliothek und die Rückkehr zeigt die Bibliothek im vorherigen Zustand (Filter, Ansicht, Auswahl)

### Requirement: Lesetypografie
Der Lesetext SHALL in einer zentrierten, begrenzten Lesebreite mit Serifenschrift und
erhöhtem Zeilenabstand dargestellt werden. Die Schriftgröße SHALL zwischen 12 und 28 px
einstellbar sein. Die Lesebreite (Textlaufweite) SHALL zwischen 480 und 900 px
einstellbar sein. Beide Änderungen SHALL sofort wirken.

#### Scenario: Großes Fenster
- **WHEN** das Fenster breiter als die Lesebreite ist
- **THEN** bleibt die Textspalte zentriert und wächst nicht über die Lesebreite hinaus

#### Scenario: Schriftgröße anpassen
- **WHEN** der Nutzer die Schrift vergrößert oder verkleinert
- **THEN** ändert sich die Anzeige sofort und bleibt im Bereich 12–28 px

#### Scenario: Textlaufweite anpassen
- **WHEN** der Nutzer die Lesebreite schmaler oder breiter stellt
- **THEN** passt sich die Textspalte sofort an und bleibt im Bereich 480–900 px

### Requirement: Lesefarbschema
Der Reader SHALL unabhängig vom App-Theme die Lesefarbschemata Hell, Sepia und
Dunkel anbieten. Ohne gespeichertes Leseschema SHALL er beim Öffnen das aktuelle
App-Theme der Verwaltung übernehmen (Dunkel → Dunkel, Hell → Hell); ein
gespeichertes Leseschema SHALL Vorrang haben. Zusätzlich SHALL sich die
Hintergrundtemperatur zwischen kalt und warm einstellen lassen; Text und
Hintergrund SHALL in jeder Einstellung lesbar bleiben.

#### Scenario: Erststart im dunklen App-Theme
- **WHEN** der Reader ohne gespeichertes Leseschema geöffnet wird, während die Verwaltung im dunklen Theme ist
- **THEN** startet der Reader im Leseschema Dunkel mit dunkler Lesefläche und heller Schrift

#### Scenario: Erststart im hellen App-Theme
- **WHEN** der Reader ohne gespeichertes Leseschema geöffnet wird, während die Verwaltung im hellen Theme ist
- **THEN** startet der Reader im Leseschema Hell

#### Scenario: Gespeichertes Leseschema hat Vorrang
- **WHEN** der Nutzer zuvor Sepia gewählt hat und die Verwaltung im dunklen Theme ist
- **THEN** startet der Reader im Leseschema Sepia

#### Scenario: Farbschema wechseln
- **WHEN** der Nutzer ein anderes Lesefarbschema wählt
- **THEN** ändert sich die Lesefläche sofort, während das App-Theme unverändert bleibt

#### Scenario: Temperatur ändern
- **WHEN** der Nutzer die Hintergrundtemperatur verstellt
- **THEN** passt sich der Hintergrundton an und der Text bleibt ausreichend kontrastreich

### Requirement: Lesetext-Beginn
Beim Öffnen SHALL der Reader das erste Kapitel mit Lesetext anzeigen und führende
Frontmatter-Kapitel wie Cover, Titel, Impressum, Copyright, Inhaltsverzeichnis oder
Newsletter überspringen. Alle Kapitel SHALL über die Kapitelwahl erreichbar bleiben.

#### Scenario: Impressum vor dem ersten Kapitel
- **WHEN** ein EPUB vor dem Lesetext Frontmatter-Kapitel enthält
- **THEN** öffnet der Reader das erste Kapitel nach dem Frontmatter

#### Scenario: Kein erkennbarer Lesetext
- **WHEN** die Heuristik kein Lesetext-Kapitel findet
- **THEN** zeigt der Reader Kapitel 1 an

### Requirement: Leseposition pro Buch
Der Reader SHALL pro Buch das zuletzt gelesene Kapitel und die Scrollposition
speichern und beim nächsten Öffnen wiederherstellen. Beim Löschen eines Buchs SHALL
die gespeicherte Leseposition entfernt werden.

#### Scenario: Weiterlesen
- **WHEN** der Nutzer ein zuvor gelesenes Buch erneut öffnet
- **THEN** erscheint dasselbe Kapitel an der ungefähr zuletzt gelesenen Stelle

#### Scenario: Kapitelwechsel
- **WHEN** der Nutzer gezielt ein anderes Kapitel wählt
- **THEN** beginnt dieses Kapitel oben, unabhängig von der gespeicherten Position

#### Scenario: Buch löschen
- **WHEN** ein Buch gelöscht wird
- **THEN** existiert für dieses Buch keine gespeicherte Leseposition mehr

### Requirement: Persistente Darstellung
Lesefarbschema, Hintergrundtemperatur, Schriftgröße und Lesebreite SHALL
sitzungsübergreifend gespeichert werden und beim nächsten Start des Readers wieder
gelten.

#### Scenario: Neustart
- **WHEN** der Nutzer die App neu startet und ein Buch öffnet
- **THEN** verwendet der Reader die zuletzt gewählten Darstellungseinstellungen

### Requirement: Zen-Modus
Der Reader SHALL einen sitzungsbezogenen Zen-Modus anbieten, der die App-Leisten
und die Reader-Werkzeugleiste ausblendet und das Fenster in den Vollbildmodus
versetzt. Der Modus SHALL sich jederzeit über eine sichtbare Aktion und die
Escape-Taste verlassen lassen und dabei den vorherigen Fenster- und
Leisten-Zustand wiederherstellen.

#### Scenario: Zen-Modus aktivieren
- **WHEN** der Nutzer im Reader den Zen-Modus wählt
- **THEN** verschwinden App-Leisten und Werkzeugleiste, das Fenster wechselt in den Vollbildmodus und Kapitel, Leseposition und Lesedesign bleiben unverändert

#### Scenario: Zen-Modus verlassen
- **WHEN** der Nutzer im Zen-Modus Escape drückt oder die sichtbare Ausstiegs-Schaltfläche wählt
- **THEN** erscheinen die Leisten wieder, der vorherige Vollbildzustand wird wiederhergestellt und die Leseposition bleibt erhalten

#### Scenario: Weiterlesen im Zen-Modus
- **WHEN** der Nutzer im Zen-Modus scrollt
- **THEN** bleibt der Zen-Modus aktiv

#### Scenario: Neuer Reader-Aufruf
- **WHEN** der Nutzer den Reader nach dem Verlassen erneut öffnet
- **THEN** startet er im normalen Modus mit sichtbaren Leisten
