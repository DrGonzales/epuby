# Spec Delta

## ADDED Requirements

### Requirement: Abgeleitete Dateien beim Löschen bereinigen

Beim bestätigten Löschen eines Buchs SHALL die App dessen Reader-Cache
entfernen und das zugehörige Cover aus dem Cover-Cache entfernen, sofern kein
anderer Datenbankeintrag mehr darauf verweist. Ein Fehler beim Entfernen dieser
abgeleiteten Dateien SHALL das Löschen von DB-Eintrag und EPUB nicht verhindern.

#### Scenario: Cover und Reader-Cache entfernen

- **WHEN** ein Buch gelöscht wird, dessen Cover kein anderes Buch referenziert und dessen Reader-Cache zur EPUB gehört
- **THEN** sind DB-Eintrag, Reader-Cache und Cover entfernt und die EPUB liegt im Papierkorb

#### Scenario: Gemeinsam referenziertes Cover bleibt

- **WHEN** ein Buch gelöscht wird und ein anderes Buch auf dieselbe Cover-Datei verweist
- **THEN** bleibt dieses Cover erhalten

#### Scenario: Fehler bei abgeleiteter Datei

- **WHEN** der Reader-Cache oder das Cover nicht entfernt werden kann
- **THEN** ist das Buch trotzdem aus der DB entfernt und seine EPUB liegt im Papierkorb

### Requirement: Papierkorb wird nicht automatisch geleert

Weder Löschen noch Sync noch App-Start SHALL vorhandene Dateien im Papierkorb
`.trash/` entfernen. Ein Leeren SHALL ausschließlich über die ausdrücklich
bestätigte Wartungsaktion möglich sein.

#### Scenario: Späteres Löschen lässt alten Papierkorb unberührt

- **WHEN** im Papierkorb bereits Dateien liegen und ein weiteres Buch gelöscht oder die App neu gestartet wird
- **THEN** bleiben die vorhandenen Papierkorb-Dateien erhalten und die neu gelöschte EPUB kommt hinzu
