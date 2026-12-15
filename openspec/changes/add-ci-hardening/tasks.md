# Tasks

## 1. CI-Workflow

- [x] 1.1 `.github/workflows/ci.yml` anlegen: Trigger Push auf `main` + Pull
  Request; Matrix ubuntu-22.04 / windows-latest (`fail-fast: false`),
  Python 3.12 mit pip-Cache; `pip install -e ".[dev]"`; Schritte `ruff check .`,
  `ruff format --check .`, `python -m unittest discover -s tests`;
  `permissions: contents: read`, Concurrency `ci-${{ github.ref }}` mit
  `cancel-in-progress: true`. Verifikation: YAML-Syntax per
  `.venv/bin/python -c "import yaml, …"` geprüft und Aufbau gegen Design
  Decision 1–5 abgeglichen; `release.yml` unverändert.
- [x] 1.2 Die exakten CI-Kommandos lokal ausführen:
  `.venv/bin/python -m unittest discover -s tests` (132 OK),
  `.venv/bin/ruff check .` und `.venv/bin/ruff format --check .` sauber.
- [ ] 1.3 Commit nach Konvention, z. B. `ci: Qualitäts-Gates für main und PRs`.
  Verifikation: `git log -1` zeigt den Commit, Tests + ruff liefen vorher grün.

## 2. Build-&-Release-Checkliste (README)

- [ ] 2.1 README-Abschnitt „Build-&-Release-Checkliste“ unter der manuellen
  GUI-Prüfung ergänzen, mit Checkboxen: Start des gebauten Binarys auf
  jungfräulichem System (Linux + Windows), Pfade mit Umlauten/Leerzeichen
  (Archiv, Export, Konfig), externes Öffnen, Import-/Export-Dialoge,
  Vollbild/Zen, Konfig-Pfade (Default, portabel, `EPUBY_CONFIG`), lange
  Dateinamen. Verifikation: Abschnitt deckt die Befundliste aus todos.md 26
  vollständig ab.
- [ ] 2.2 README-Testzahl korrigieren (125 → 132). Verifikation: `grep` findet
  keine 125 mehr im README.
- [ ] 2.3 Tests + ruff laufen lassen, dann Commit, z. B.
  `docs: Build-&-Release-Checkliste ergänzt`. Verifikation: 132 Tests OK,
  ruff sauber, `git log -1` zeigt den Commit.

## 3. Stand-Dokumentation

- [ ] 3.1 todos.md 26 abhaken (CI + Checkliste erledigt, Befundlage
  dokumentieren) und KONZEPT.md §9 auf den neuen Stand bringen (CI-Workflow,
  Checkliste, Hinweis dass Release-Trigger erst Todo 27 umverdrahtet).
  Verifikation: beide Dokumente nennen CI und Checkliste konsistent.
- [ ] 3.2 Tests + ruff laufen lassen, dann Commit, z. B.
  `docs: Todo 26 und Konzept-Stand nach CI-Härtung`. Verifikation: 132 Tests
  OK, ruff sauber, `git log -1` zeigt den Commit.

## 4. Integration und manuelle Härtung

- [ ] 4.1 Mit Nutzer-Freigabe pushen und den ersten CI-Lauf auf GitHub
  beobachten: beide Matrix-Jobs (Linux + Windows) grün, kein Release wird
  erstellt/verändert. Verifikation: Actions-Run zeigt zwei grüne Jobs;
  „latest“-Release unverändert (CI hat keinen Schreibzugriff).
- [ ] 4.2 Checkliste einmal durchgehen (GUI-Teile gemeinsam mit dem Nutzer,
  Linux lokal; Windows-Abdeckung über CI + Nutzer-Test des Builds). Befunde
  festhalten: kleine Fixes direkt mit eigenem Commit + Tests, größere als
  neues Todo in todos.md. Verifikation: Befundliste abgearbeitet oder
  „keine Befunde“ in todos.md 26 vermerkt.
- [ ] 4.3 Gesamtlauf: `.venv/bin/python -m unittest discover -s tests` grün,
  `.venv/bin/ruff check .` und `.venv/bin/ruff format --check .` sauber;
  `openspec validate add-ci-hardening` valide.

## Workflow follow-up

- Change nach Nutzer-Review archivieren (`/openspec-archive-change`), Delta
  `ci` in die Baseline mergen; todos.md/KONZEPT dabei final abgleichen.
- Danach Todo 27 (Release über Tags) als eigenen Change vorschlagen:
  `release.yml`-Trigger auf Tags umverdrahten, `main` löst nur noch CI aus.