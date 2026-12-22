# Spec Delta

## ADDED Requirements

### Requirement: Seitenweises Blättern über das gesamte Buch
Der Reader SHALL den Text in Seiten innerhalb der sichtbaren Lesefläche
darstellen. „Nächste Seite“ und „Vorherige Seite“ SHALL über Kapitelgrenzen
hinweg funktionieren: am Ende eines Kapitels führt die nächste Seite auf die
erste Seite des folgenden Kapitels, am Anfang auf die letzte Seite des
vorherigen Kapitels. Am Buchanfang und am Buchende SHALL die Navigation ohne
Fehler stehen bleiben. Eine sichtbare Anzeige SHALL die aktuelle Seite und die
Seitenanzahl nennen.

#### Scenario: Seite innerhalb eines Kapitels blättern
- **WHEN** der Nutzer „Nächste Seite“ auslöst und das Kapitel weitere Seiten hat
- **THEN** erscheint die nächste Seite desselben Kapitels und die Seitenanzeige aktualisiert sich

#### Scenario: Kapitelgrenze vorwärts
- **WHEN** der Nutzer auf der letzten Seite eines Kapitels „Nächste Seite“ auslöst
- **THEN** erscheint die erste Seite des nächsten Kapitels

#### Scenario: Kapitelgrenze rückwärts
- **WHEN** der Nutzer auf der ersten Seite eines Kapitels (außer dem ersten) „Vorherige Seite“ auslöst
- **THEN** erscheint die letzte Seite des vorherigen Kapitels

#### Scenario: Buchgrenzen
- **WHEN** der Nutzer auf der ersten Seite des ersten bzw. letzten Seite des letzten Kapitels weiter/rückwärts blättert
- **THEN** bleibt der Reader an dieser Stelle ohne Fehler stehen

#### Scenario: Klick-Zonen
- **WHEN** der Nutzer in die linke bzw. rechte Klick-Zone der Lesefläche klickt
- **THEN** wird die vorherige bzw. nächste Seite angezeigt, während Textauswahl und interne Links in der Mitte unverändert funktionieren

### Requirement: Umbruch an die sichtbare Lesefläche
Die Seitenhöhe SHALL der sichtbaren Lesefläche entsprechen; die Seitenanzahl
SHALL sich aus der tatsächlich gerenderten Inhaltshöhe des Kapitels ergeben,
einschließlich Überschriften, Absätzen, Listen, Bildern und Tabellen. Bei
Änderung von Fenstergröße, Schriftgröße oder Lesebreite SHALL der Umbruch neu
berechnet und die aktuelle Seite lesbar bleiben.

#### Scenario: Fenstergröße ändern
- **WHEN** das Fenster vergrößert oder verkleinert wird
- **THEN** passt sich die Seitenhöhe an die neue sichtbare Fläche an, die Seitenanzahl wird neu berechnet und die aktuelle Seite bleibt im lesbaren Bereich

#### Scenario: Schriftgröße oder Lesebreite ändern
- **WHEN** der Nutzer Schriftgröße oder Lesebreite ändert
- **THEN** wird der Umbruch anhand der neuen Inhaltshöhe neu berechnet und die Leseposition bleibt gültig

## MODIFIED Requirements

### Requirement: Kapitel in Lesereihenfolge
Der Reader SHALL die Kapitel entlang der EPUB-Spine anzeigen und Titel aus dem
Inhaltsverzeichnis übernehmen (EPUB3-Nav-Dokument, EPUB2-NCX); Kapitel ohne
TOC-Eintrag heißen „Kapitel N“.

#### Scenario: Navigation per Dropdown und Buttons
- **WHEN** der Nutzer ein Kapitel wählt oder vor/zurück klickt
- **THEN** wird die erste Seite des Kapitels angezeigt und die Buttons sind an den Grenzen deaktiviert

### Requirement: Leseposition pro Buch
Der Reader SHALL pro Buch das zuletzt gelesene Kapitel und die Seitenzahl
innerhalb des Kapitels speichern und beim nächsten Öffnen wiederherstellen.
Bestehende Positionsdaten mit Scroll-Offset ohne Seitenzahl SHALL auf Seite 0
des gespeicherten Kapitels beginnen. Beim Löschen eines Buchs SHALL die
gespeicherte Leseposition entfernt werden.

#### Scenario: Weiterlesen
- **WHEN** der Nutzer ein zuvor gelesenes Buch erneut öffnet
- **THEN** erscheint dasselbe Kapitel auf derselben Seite

#### Scenario: Kapitelwechsel
- **WHEN** der Nutzer gezielt ein anderes Kapitel wählt
- **THEN** beginnt dieses Kapitel auf der ersten Seite, unabhängig von der gespeicherten Position

#### Scenario: Alte Positionsdaten ohne Seitenzahl
- **WHEN** eine vor diesem Change gespeicherte Leseposition mit Scroll-Offset geladen wird
- **THEN** öffnet der Reader das gespeicherte Kapitel auf der ersten Seite

#### Scenario: Buch löschen
- **WHEN** ein Buch gelöscht wird
- **THEN** existiert für dieses Buch keine gespeicherte Leseposition mehr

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
- **WHEN** der Nutzer im Zen-Modus eine Seite blättert
- **THEN** bleibt der Zen-Modus aktiv und die neue Seite wird angezeigt

#### Scenario: Neuer Reader-Aufruf
- **WHEN** der Nutzer den Reader nach dem Verlassen erneut öffnet
- **THEN** startet er im normalen Modus mit sichtbaren Leisten
