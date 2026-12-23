# ui-library Specification

## Purpose

Die Bibliotheks-Oberfläche ist modern (Dark Mode default), luftig und robust:
Das Cover-Raster bleibt bei jeder Fenstergröße lesbar, der Einstieg
freundliche Atmosphäre.

## Requirements

### Requirement: Rasteransicht
Die App SHALL die Bibliothek als Cover-Rasteransicht (Kacheln mit Cover, Titel,
Autor, Sprach-Chip, Jahr) anbieten; eine Listenansicht oder einen Umschalter
zwischen Raster und Liste SHALL es nicht geben. Dark Mode ist Default,
Light/Dark zur Laufzeit umschaltbar.

#### Scenario: Nur Rasteransicht
- **WHEN** der Nutzer die Bibliothek öffnet
- **THEN** erscheint das Cover-Raster ohne Ansichts-Umschalter und ohne Listenansicht, Suche/Filter bleiben wirksam

### Requirement: Kein Textüberlauf im Raster
Raster-Kacheln SHALL ihren Textblock innerhalb der Kachelgrenzen halten, auch
wenn Spalten schmaler werden (Cover füllt den Restplatz, Titel max. 2 Zeilen mit
Ellipsis).

#### Scenario: Schmales Fenster
- **WHEN** das Fenster so schmal ist, dass Kacheln schrumpfen
- **THEN** bleibt aller Text innerhalb der Kachel und wird ggf. mit Ellipsis gekürzt

### Requirement: Detailansicht mit Aktionsleiste
Der Detail-Dialog SHALL links das Cover, rechts Metadaten (editierbar +
Datei-Infos) und unten eine Aktionsleiste zeigen: Löschen (links, mit Rückfrage),
Zurück, Exportieren, Lesen, Speichern.

#### Scenario: Löschen aus der Detailansicht
- **WHEN** der Nutzer „Löschen“ klickt
- **THEN** erscheint die Rückfrage (siehe delete-trash), erst danach wird gelöscht

### Requirement: Splashscreen zum Start
Die App SHALL beim Start einen Splashscreen mit „Happy reading“ und dem
Jahreszeiten-Bild (meteorologische Monate, aus `resources/`) zeigen, der nach
2 Sekunden oder per Klick verschwindet.

#### Scenario: Start im Dezember
- **WHEN** die App im Dezember startet
- **THEN** zeigt der Splash das Winter-Bild mit „Happy reading“ und blendet danach aus

### Requirement: Mehrfachauswahl
Die Bibliothek SHALL eine Mehrfachauswahl ohne Auswahl-Modus und ohne Checkboxen
bieten: Ausgewählte Kacheln sind ausschließlich durch eine Umrandung
gekennzeichnet; die Filter-Toolbar bleibt sichtbar, und eine Auswahl-Leiste
(Anzahl, Exportieren, Bearbeiten, Löschen, Alle sichtbaren, Aufheben) erscheint
darunter, sobald Bücher ausgewählt sind. Ändern Suche oder Filter die Anzahl
der angezeigten Bücher, werden Auswahl und Anker verworfen; Sortierwechsel und
Refresh ohne geänderte Trefferzahl erhalten sie. Änderungen werden unmittelbar
ohne Flackern oder Neusortierung sichtbar.

#### Scenario: Zwei Bücher auswählen
- **WHEN** der Nutzer zwei Bücher auswählt
- **THEN** bleibt die Filter-Toolbar sichtbar, erscheint darunter die Auswahl-Leiste mit „2 ausgewählt“, sind Exportieren, Bearbeiten und Löschen verfügbar und tragen die ausgewählten Kacheln eine Umrandung

#### Scenario: Filterwechsel mit geänderter Trefferzahl
- **WHEN** Bücher ausgewählt sind und der Nutzer Suche oder Filter ändert, sodass sich die Anzahl der angezeigten Bücher ändert
- **THEN** werden Auswahl und Anker verworfen, die Auswahl-Leiste verschwindet und die Filter-Toolbar bleibt sichtbar

#### Scenario: Sortierung oder Filter mit gleicher Trefferzahl
- **WHEN** Bücher ausgewählt sind und der Nutzer nur sortiert oder Suche/Filter ändert, ohne die Anzahl der angezeigten Bücher zu ändern
- **THEN** bleiben Auswahl und Anker erhalten

#### Scenario: Auswahl aufheben
- **WHEN** der Nutzer „Aufheben“ klickt, `Esc` drückt oder die letzte Auswahl abwählt
- **THEN** ist die Auswahl leer und die Auswahl-Leiste verschwindet, während die Filter-Toolbar sichtbar bleibt

#### Scenario: Einzelne Kachel umschalten
- **WHEN** der Nutzer die Auswahl einer Kachel per Mausgeste ändert
- **THEN** aktualisieren sich unmittelbar nur die betroffene Kachel, die Auswahl-Leiste und bei Bedarf der Anker, während die übrigen Kacheln unverändert dargestellt und nicht neu sortiert werden

### Requirement: Kontextmenü
Kacheln SHALL ein Rechtsklick-Menü bieten: Exportieren, Löschen (mit Rückfrage),
Metadaten bearbeiten, Zu Sammlung hinzufügen und Internet-Suche nach Titel bzw.
Autor. Ein Rechtsklick SHALL die aktive Auswahl nicht verändern. Gehört das
angeklickte Buch zur Auswahl, wirken die Aktionen auf die gesamte Auswahl, sonst
auf das Einzelbuch; bei genau einem betroffenen Buch öffnet „Metadaten bearbeiten
…“ die Detailansicht. Die Internet-Suche öffnet den System-Browser mit einer
Suchanfrage.

#### Scenario: Rechtsklick auf ein einzelnes Buch
- **WHEN** der Nutzer ohne aktive Auswahl ein Buch rechtsklickt und „Exportieren …“ wählt
- **THEN** öffnet sich der Export-Dialog für dieses Buch

#### Scenario: Rechtsklick auf ein ausgewähltes Buch
- **WHEN** mehrere Bücher ausgewählt sind und der Nutzer eines davon rechtsklickt und „Löschen“ wählt
- **THEN** bleibt die Auswahl unverändert und es erscheint eine gemeinsame Rückfrage für alle ausgewählten Bücher

#### Scenario: Rechtsklick auf ein nicht ausgewähltes Buch
- **WHEN** mehrere Bücher ausgewählt sind und der Nutzer ein anderes Buch rechtsklickt
- **THEN** bleibt die Auswahl unverändert und die gewählte Aktion wirkt nur auf das angeklickte Buch

#### Scenario: Metadaten bearbeiten in der Mehrfachauswahl
- **WHEN** mehrere Bücher ausgewählt sind und der Nutzer eines davon rechtsklickt und „Metadaten bearbeiten …“ wählt
- **THEN** bleibt die Auswahl unverändert und der Dialog „Metadaten bearbeiten“ öffnet sich für alle ausgewählten Bücher

#### Scenario: Metadaten bearbeiten für ein Einzelbuch
- **WHEN** genau ein Buch betroffen ist und der Nutzer im Kontextmenü „Metadaten bearbeiten …“ wählt
- **THEN** öffnet sich die Detailansicht dieses Buchs

#### Scenario: Internet-Suche
- **WHEN** der Nutzer „Internet-Suche: Titel“ wählt
- **THEN** öffnet sich der System-Browser mit einer Suche nach dem Buchtitel

#### Scenario: Zu Sammlung hinzufügen in der Mehrfachauswahl
- **WHEN** mehrere Bücher ausgewählt sind und der Nutzer eines davon rechtsklickt und „Zu Sammlung hinzufügen …“ wählt
- **THEN** bleibt die Auswahl unverändert und der Dialog ordnet die gewählte Sammlung allen ausgewählten Büchern zu bzw. entfernt sie

### Requirement: Über-Dialog mit App- und Laufzeitinformationen

Die AppBar SHALL einen Info-Zugang bieten, der einen Dialog „Über epuby“ mit
App-Version, Flet- und Python-Version, DB-Pfad, Archiv-Pfad, Lizenz (Apache 2.0)
und Repository-Link öffnet. Die App-Version stammt aus den installierten
Paketmetadaten; fehlen sie (Quellstart ohne Installation), SHALL `0.1.0`
angezeigt werden.

#### Scenario: Dialog öffnen
- **WHEN** der Nutzer den Info-Button in der AppBar klickt
- **THEN** erscheint „Über epuby“ mit App-Version, Flet-/Python-Version, DB- und Archiv-Pfad, Lizenz und Repository-Link

#### Scenario: Versions-Fallback ohne Paketmetadaten
- **WHEN** die installierten Paketmetadaten fehlen
- **THEN** zeigt der Dialog als App-Version `0.1.0`

#### Scenario: Repository-Link öffnen
- **WHEN** der Nutzer den GitHub-Link im Dialog anklickt
- **THEN** öffnet sich `https://github.com/DrGonzales/epuby` im Standardbrowser

#### Scenario: Dialog schließen
- **WHEN** der Nutzer „Schließen“ klickt
- **THEN** wird der Dialog geschlossen und die Bibliothek bleibt unverändert

### Requirement: App-Version im Header

Das Badge in der AppBar SHALL die laufende App-Version im Format `vX.Y.Z`
anzeigen (aus den installierten Paketmetadaten, Fallback `v0.1.0`); der
bisherige Platzhalter „M1 · SQLite“ SHALL entfallen.

#### Scenario: Header zeigt Version
- **WHEN** die Bibliothek geladen ist
- **THEN** zeigt das Badge in der AppBar `v0.1.0` bzw. die installierte Version statt „M1 · SQLite“

#### Scenario: Quellstart ohne Metadaten
- **WHEN** die Paketmetadaten fehlen
- **THEN** zeigt das Badge `v0.1.0`

### Requirement: Auswahlanzeige ohne Auswahl-Modus
Die Bibliothek SHALL ausgewählte Bücher ausschließlich durch eine Umrandung an
Kacheln kennzeichnen; Checkboxen und ein Umschalter für einen
Auswahl-Modus SHALL es nicht geben. Die Filter-Toolbar bleibt stets sichtbar;
die Auswahl-Leiste erscheint zusätzlich darunter, sobald mindestens ein Buch
ausgewählt ist.

#### Scenario: Nur Umrandung statt Checkboxen
- **WHEN** ein Buch ausgewählt oder abgewählt wird
- **THEN** zeigt die Kachel eine Umrandung bzw. keine Umrandung, und es erscheinen keine Checkboxen und kein Auswahl-Modus-Umschalter

#### Scenario: Auswahl-Leiste unter der Toolbar
- **WHEN** mindestens ein Buch ausgewählt ist
- **THEN** bleibt die Filter-Toolbar sichtbar und die Auswahl-Leiste wird zusätzlich darunter angezeigt

#### Scenario: Leere Auswahl blendet nur die Leiste aus
- **WHEN** kein Buch ausgewählt ist
- **THEN** ist die Auswahl-Leiste ausgeblendet und die Filter-Toolbar weiterhin sichtbar

### Requirement: Auswahlgesten mit der Maus
Kacheln SHALL eine direkte Maus-Mehrfachauswahl unterstützen:
Einfachklick wählt nur das angeklickte Buch aus und setzt den Anker;
`Strg+Klick` schaltet das angeklickte Buch in der Auswahl um und setzt den
Anker; `Shift+Klick` wählt den Bereich vom Anker bis zum angeklickten Buch in
der aktuell sichtbaren Reihenfolge und ersetzt die bisherige Auswahl. Fehlt der
Anker im sichtbaren Bestand, wählt `Shift+Klick` nur das angeklickte Buch. Ein
Rechtsklick SHALL die Auswahl nicht verändern.

#### Scenario: Einfachklick wählt nur dieses Buch
- **WHEN** mehrere Bücher ausgewählt sind und der Nutzer ein anderes Buch einfach anklickt
- **THEN** ist anschließend nur dieses Buch ausgewählt und der Anker liegt auf ihm

#### Scenario: Strg+Klick erweitert und reduziert die Auswahl
- **WHEN** der Nutzer bei gedrückter Strg-Taste ein nicht ausgewähltes Buch anklickt und danach bei weiterhin gedrückter Strg-Taste ein ausgewähltes Buch anklickt
- **THEN** kommt das erste Buch zur Auswahl hinzu, wird das zweite aus der Auswahl entfernt und liegt der Anker jeweils auf dem zuletzt angeklickten Buch

#### Scenario: Shift+Klick wählt den Bereich vom Anker
- **WHEN** Bücher in der sichtbaren Reihenfolge angezeigt werden, der Nutzer ein Buch als Anker setzt und bei gedrückter Shift-Taste ein weiteres sichtbares Buch anklickt
- **THEN** enthält die Auswahl alle Bücher vom Anker bis zum angeklickten Buch einschließlich, und die bisherige Auswahl wird ersetzt

#### Scenario: Shift+Klick ohne sichtbaren Anker
- **WHEN** der Anker ausgeblendet oder nicht vorhanden ist und der Nutzer ein Buch mit gedrückter Shift-Taste anklickt
- **THEN** ist nur das angeklickte Buch ausgewählt

#### Scenario: Rechtsklick verändert die Auswahl nicht
- **WHEN** Bücher ausgewählt sind und der Nutzer eines davon oder ein anderes Buch rechtsklickt
- **THEN** bleibt die Auswahl unverändert und das Kontextmenü öffnet sich an der Zeigerposition

### Requirement: Doppelklick öffnet Detail-Editor
Ein Doppelklick auf eine Kachel SHALL den Detail-Editor des
angeklickten Buches öffnen. Der erste Klick darf das Buch unmittelbar
auswählen, ohne dass der Einzelklick auf das Ende eines Doppelklick-Fensters
wartet. Zwei schnelle Klicks auf verschiedene Bücher sowie Klicks mit Strg oder
Shift SHALL nicht als Doppelklick gelten.

#### Scenario: Doppelklick öffnet den Detail-Editor
- **WHEN** der Nutzer ohne gedrückte Strg-/Shift-Taste zweimal schnell auf dieselbe Kachel klickt
- **THEN** öffnet sich der Detail-Editor dieses Buches

#### Scenario: Einzelklick bleibt unmittelbar
- **WHEN** der Nutzer ein Buch einfach anklickt
- **THEN** ändert sich die Auswahl sofort, ohne auf ein mögliches zweites Klick-Ereignis zu warten

#### Scenario: Schnelle Klicks auf verschiedene Bücher
- **WHEN** der Nutzer innerhalb des Doppelklick-Fensters zwei verschiedene Bücher anklickt
- **THEN** gelten beide Klicks als Einzelklicks und es öffnet sich kein Detail-Editor

#### Scenario: Klicks mit Modifier öffnen keinen Detail-Editor
- **WHEN** der Nutzer bei gedrückter Strg- oder Shift-Taste zweimal auf dasselbe Buch klickt
- **THEN** wirken die Klicks nur gemäß der Auswahlgeste und es öffnet sich kein Detail-Editor

### Requirement: Reaktionsschnelle Bibliothek bei großem Bestand
Die Bibliothek SHALL auch bei rund 1.000 Büchern auf Suche, Filterwechsel,
Sammlungsänderungen und Sammelauswahl ohne spürbare Blockade reagieren. Bei
einem Refresh SHALL sie unveränderte Kacheln samt Kontextmenü wiederverwenden
und nur neue oder geänderte Bücher neu aufbauen. Mehrere gleichzeitig geänderte
Auswahlumrandungen SHALL in einem gebündelten UI-Update erscheinen; für das
Pruning der Auswahl SHALL nur der ausgewählte bzw. verankerte ID-Bereich
abgefragt werden.

#### Scenario: Suche und Zurücksetzen bei großem Bestand
- **WHEN** die Bibliothek rund 1.000 Bücher enthält und der Nutzer eine Suche eingibt und wieder leert
- **THEN** bleiben bereits dargestellte Kacheln und Kontextmenüs erhalten und die Ansicht aktualisiert sich ohne vollständigen Neuaufbau aller Kacheln

#### Scenario: Geänderte Metadaten
- **WHEN** ein Buch umbenannt wird und die Bibliothek danach aktualisiert wird
- **THEN** wird nur die Kachel dieses Buchs neu aufgebaut, während die übrigen Kacheln unverändert weiterverwendet werden

#### Scenario: Alle sichtbaren auswählen
- **WHEN** der Nutzer bei rund 1.000 sichtbaren Büchern „Alle sichtbaren“ wählt oder die Auswahl aufhebt
- **THEN** erscheinen alle Umrandungen in einem gebündelten Raster-Update statt in einer Einzelaktualisierung je Kachel

#### Scenario: Auswahl-Pruning nach Löschung
- **WHEN** ein ausgewähltes Buch außerhalb der Ansicht aus der DB entfernt und die Bibliothek aktualisiert wird
- **THEN** verschwindet nur dieses Buch aus Auswahl und Anker, ohne dass alle Bücher geladen werden
