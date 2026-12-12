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
