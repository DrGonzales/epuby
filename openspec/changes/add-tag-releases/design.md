# Design

## Context

Siehe proposal.md („Why"). Bestand: `release.yml` triggert auf `main`-Push +
`workflow_dispatch`, baut auf ubuntu-22.04/windows-latest (Python 3.12, Tests
vor Build), benennt Assets plattformweise um und ersetzt das „latest“-Release
per `gh release delete/create`. `scripts/build_desktop.py` holt die Version
bereits aus `importlib.metadata` (→ `pyproject.toml`, aktuell `0.1.0`). `ci.yml`
(Change `add-ci-hardening`) prüft `main`/PRs und bleibt unverändert. Das README
verlinkt „Releases → latest“ und verspricht Ersatz bei jedem main-Push.

## Goals / Non-Goals

**Goals:**

- Reproduzierbare, versionierte Releases: Tag = Version = Asset-Name =
  README-Version.
- Harter Abbruch bei Tag/Version-Diskrepanz, bevor gebaut oder veröffentlicht
  wird.
- Release-Notes mit Tag-Info und Änderungs-Verlauf, ohne manuelle Pflege.

**Non-Goals:**

- Keine Pre-Releases/Release-Kanäle (nur `vX.Y.Z`), kein Code-Signing.
- Keine Änderung an `ci.yml`, App-Code oder Build-Skript.
- About-Dialog (22) folgt separat.

## Decisions

1. **Trigger nur `push: tags: ["v*"]`.** `main`-Push und `workflow_dispatch`
   entfallen; fehlgeschlagene Läufe werden über die Actions-UI re-runned.
   Alternative „workflow_dispatch behalten" verworfen: ein Dispatch auf einem
   Branch hätte keine Tag-Version und würde die Versionsprüfung verwässern.

2. **Versionsprüfung als eigener `check`-Job** (ubuntu-latest, bash) vor der
   Build-Matrix: Tag-Format `v\d+\.\d+\.\d+` validieren und `GITHUB_REF_NAME[1:]`
   gegen `pyproject.toml → project.version` prüfen; bei Abweichung `exit 1`.
   Vorteile: scheitert, bevor zwei Build-Maschinen starten, und umgeht die
   Windows-Shell (pwsh kann kein Heredoc). Alternative grep auf die Versionszeile
   verworfen: fragil bei Formatierungsänderungen.

3. **Assets tragen den Tag:** `epuby-${{ github.ref_name }}-linux-x86_64` bzw.
   `…-windows-x86_64.exe`; Rename-Schritte wie bisher, nur mit Tag im Namen.
   Matrix, Tests-vor-Build und `fail-fast: false` bleiben.

4. **Release-Job:** Artefakte laden, dann
   `gh release create "$TAG" release/* --title "epuby $TAG" --notes "<Kopf>"
   --generate-notes --latest`. Der Notes-Kopf nennt Version/Tag, Commit-SHA,
   Workflow-Run-Link und Plattform-Hinweise (Linux: GTK 3, `chmod +x`;
   Windows: SmartScreen, WebView2); `--generate-notes` hängt den Änderungs-
   Verlauf seit dem vorherigen Release an. `--latest` markiert das neueste
   Release für GitHubs `/releases/latest`-Seite – kein bewegliches „latest“-
   Release mehr. `permissions: contents: write`, Concurrency
   `release-${{ github.ref_name }}` **ohne** `cancel-in-progress` (ein
   laufendes Release wird nicht abgebrochen). `GH_REPO` bleibt gesetzt
   (Job ohne Checkout).

5. **Altes „latest“ einmalig entfernen** (Release + Tag, mit Nutzer-Rückfrage):
   per GitHub-UI oder `gh release delete latest --yes --cleanup-tag` (gh ist
   lokal nicht installiert; UI-Weg dokumentiert). Danach zeigt die Release-
   Seite nur versionierte Releases; `/releases/latest` resolves automatisch
   auf das neueste.

6. **README pflegt die Version passend zum Tag:** Download-Abschnitt nennt
   „Aktuelle Version: vX.Y.Z“, verlinkt die Release-Seite und zeigt das
   Namensschema `epuby-vX.Y.Z-…`. Neuer **Version-Bump-Prozess** als Checkliste:
   pyproject bumpen → README-Version aktualisieren → Commit (`chore: Version
   vX.Y.Z`) → `git tag vX.Y.Z` → Tag pushen → Workflow veröffentlicht. Die
   README-Version ist damit Teil des Bumps, nicht automatisiert.

7. **Erstes Tag-Release mit dem Nutzer abstimmen:** `v0.1.0` (entspricht
   aktuellem pyproject) oder Bump (z. B. `0.2.0`) – Entscheidung bei der
   Umsetzung, kein Planungs-Blocker.

## Risks / Trade-offs

- **Tag ohne Bump gepusht** → Versionsprüfung bricht ab (gewollter Schutz);
  Korrektur: pyproject bumpen, Commit, Tag neu setzen (alten Tag löschen).
- **Tag-Tippfehler** (`0.1.0` ohne `v`, `v1.2`) → kein Trigger bzw. Abbruch;
  Konvention im README dokumentiert.
- **Alte „latest“-Links/bookmarks** → `/releases/latest`-URL funktioniert
   weiter (GitHub-Semantik „neuestes Release“); README im selben Change
   umgestellt.
- **Erstes Release ohne vorheriges versioniertes Release** → `--generate-notes`
   listet die gesamte Historie; akzeptabel, ggf. manuell kürzen.

## Migration Plan

Einmalig: altes „latest“-Release + Tag entfernen (Rückfrage), erstes `vX.Y.Z`
pushen, Lauf/Release prüfen. Rollback: `release.yml` per `git revert`
zurücksetzen; keine Datenmigration.