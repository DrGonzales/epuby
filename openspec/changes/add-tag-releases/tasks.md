# Tasks

## 1. Release-Workflow auf Tags umstellen

- [x] 1.1 `.github/workflows/release.yml` umverdrahten: Trigger nur
  `push: tags: ["v*"]` (main + workflow_dispatch entfernen); neuer Schritt
  „Version prüfen" nach setup-python (Tag-Format `v\d+\.\d+\.\d+` +
  `tomllib`-Vergleich mit `pyproject.toml`, Abbruch vor Install/Build);
  Assets `epuby-${{ github.ref_name }}-linux-x86_64` bzw. `…-windows-x86_64.exe`;
  Release-Job: `gh release create "$TAG" … --title "epuby $TAG" --notes <Kopf
  mit Version/Tag/Commit/Run-Link/Plattform-Hinweisen> --generate-notes
  --latest`, Concurrency `release-${{ github.ref_name }}` ohne
  `cancel-in-progress`, `permissions: contents: write`, `GH_REPO` bleibt.
  Verifikation: YAML-Syntax per PyYAML geprüft, Aufbau gegen Design 1–4
  abgeglichen; `ci.yml` unverändert.
- [x] 1.2 Versionsprüf-Logik lokal trocken üben: Snippet mit passendem
  Tag/Version-Paar und mit Diskrepanz ausführen. Verifikation: passend →
  Exit 0, Diskrepanz/Formatfehler → Exit 1.
- [x] 1.3 Tests + ruff laufen lassen, dann Commit, z. B.
  `ci: Release-Pipeline auf Tag-Trigger umstellen`. Verifikation: 132 Tests
  OK, ruff sauber, `git log -1` zeigt den Commit.

## 2. README: Download-Abschnitt und Version-Bump-Prozess

- [x] 2.1 README-Installation umstellen: „Aktuelle Version: vX.Y.Z“-Zeile,
  Link auf die Release-Seite, versioniertes Namensschema `epuby-vX.Y.Z-…`
  statt fester „latest“-Dateinamen; Satz „bei jedem Push auf main ersetzt“
  entfernen. Neuen Abschnitt „Version-Bump-Prozess“ ergänzen (pyproject →
  README-Version → Commit → Tag → Push → Workflow). Verifikation: keine
  „latest“-Automatik-Versprechen mehr im README; Namensschema stimmt mit
  Workflow überein.
- [x] 2.2 Tests + ruff laufen lassen, dann Commit, z. B.
  `docs: Versionierte Downloads und Version-Bump-Prozess`. Verifikation:
  132 Tests OK, ruff sauber, `git log -1` zeigt den Commit.

## 3. Stand-Dokumentation

- [x] 3.1 todos.md 27 auf den neuen Stand bringen (Workflow/README erledigt,
  erstes Tag-Release ausstehend) und KONZEPT.md §9/§11 aktualisieren
  (Tag-Releases statt „latest“, Verweis auf Change `add-tag-releases`).
  Verifikation: beide Dokumente konsistent, kein „latest“-Versprechen mehr.
- [x] 3.2 Tests + ruff laufen lassen, dann Commit, z. B.
  `docs: Todo 27 und Konzept-Stand nach Tag-Release-Umbau`. Verifikation:
  132 Tests OK, ruff sauber, `git log -1` zeigt den Commit.

## 4. Erstes Tag-Release (mit Nutzer)

- [x] 4.1 Version mit dem Nutzer abstimmen (`v0.1.0` oder Bump, z. B.
  `0.2.0`); bei Bump: `pyproject.toml` + README-Version aktualisieren,
  Tests + ruff, Commit `chore: Version vX.Y.Z`. Verifikation: Tag-Version ==
  pyproject == README.
- [ ] 4.2 Altes „latest“-Release samt Tag mit Nutzer-Rückfrage entfernen
  (GitHub-UI oder `gh release delete latest --yes --cleanup-tag`).
  Verifikation: Release-Liste enthält kein „latest“ mehr.
- [x] 4.3 Tag pushen und den Workflow beobachten: Versionsprüfung grün,
  beide Builds grün, Release „epuby vX.Y.Z“ mit versionierten Assets und
  Tag-Info/Changelog veröffentlicht; `/releases/latest` zeigt darauf.
  Verifikation: Release-Seite + API-Check (Assets, Notes, Tag).
- [ ] 4.4 todos.md 27 endgültig abhaken, KONZEPT final abgleichen; Tests +
  ruff, Commit, z. B. `docs: Todo 27 abgeschlossen – erstes Tag-Release`.
  Verifikation: 132 Tests OK, ruff sauber, Doku nennt Version/Tag konsistent.

## Workflow follow-up

- Change nach Nutzer-Review archivieren (`/openspec-archive-change`), Delta
  `release` in die Baseline mergen.
- Danach Todo 22 (About-Dialog) als eigenen Change vorschlagen – Version/
  Build-Angaben stammen jetzt aus dem Tag-Release.
- Offen aus `add-ci-hardening`: Task 4.2 (manuelle Build-&-Release-Checkliste
  mit dem Nutzer) bleibt eigenständig bestehen.