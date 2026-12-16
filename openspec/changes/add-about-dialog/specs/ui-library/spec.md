# Spec Delta

## ADDED Requirements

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
