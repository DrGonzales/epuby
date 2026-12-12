# AGENTS.md – epuby

EPUB-Bibliotheksverwaltung: Flet 1.1.4 (Desktop, Dark Mode) + SQLite/FTS5 + Markdown-Reader.
Entscheidungen & Stand: `KONZEPT.md` · Roadmap: `todos.md` · Specs/Changes: `openspec/`.

## Befehle

- Setup: `.venv/bin/python -m pip install -e ".[dev]"`
- Tests: `.venv/bin/python -m unittest discover -s tests` (unittest, **kein pytest**)
- Lint/Format: `.venv/bin/ruff check .` und `.venv/bin/ruff format --check .` – müssen sauber sein
- App: `epuby` (oder `python epuby.py`; GUI headless nicht startbar; UI-Tests nutzen Stub-Page/Import-Smoke)

## Git: Conventional Commits (Pflicht)

Format: `<typ>(<scope>): <Beschreibung>` – Imperativ, ≤ 72 Zeichen, Deutsch oder Englisch.

- Typen: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `perf`, `build`, `ci`
- Scopes (optional): `core`, `db`, `ui`, `reader`, `config`, `openspec`, …
- Breaking Changes: `feat!:` / `fix!:` oder `BREAKING CHANGE:`-Footer
- Ein Commit pro abgeschlossener Task-Gruppe (OpenSpec-Apply); **vor** jedem Commit Tests + ruff
- Beispiele:
  - `feat(ui): Mehrfachauswahl mit Auswahl-Leiste`
  - `fix(core): Archiv-Ordner bei Bedarf anlegen`
  - `chore(openspec): Change add-selection-workflows archiviert`
- Keine persönlichen Daten committen (`archive/`, `data/`, `import/`, `metadata.json` sind ignoriert)

## OpenSpec-Workflow

Neue Features spec-getrieben: `/openspec-propose` → Review durch den Nutzer →
`/openspec-apply-change` → `/openspec-archive-change`. Harte Entscheidungen stehen in
`openspec/config.yaml` (Metadaten nur DB, Archiv = Quelle der Wahrheit, Export = Kopie,
Löschen = Rückfrage + Papierkorb `.trash/`).

## Struktur

Kernlogik framework-unabhängig in `epuby/core` + `epuby/db`; UI ausschließlich in
`epuby/ui` (app, views, components). Flet-API-Referenz ist die installierte Version
in `.venv/lib/python3.12/site-packages/flet`, nicht ältere Online-Doku.
