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
