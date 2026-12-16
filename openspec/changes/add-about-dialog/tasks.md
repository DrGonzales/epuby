# Tasks

## 1. About-Modul und Tests

- [ ] 1.1 `epuby/ui/components/about.py` anlegen: `REPO_URL`-Konstante,
  `about_entries(cfg)` (App-Version, Flet, Python, DB-Pfad, Archiv-Pfad,
  Lizenz Apache 2.0) und `build_about_dialog(cfg, page)` mit Schließen-Button
  und GitHub-Link. Verifikation: Import-Smoke.
- [ ] 1.2 `tests/test_about.py` anlegen: Einträge enthalten Version/Pfade/
  Lizenz, Fallback `0.1.0` bei fehlenden Metadaten (Mock), `REPO_URL` korrekt.
  Verifikation: neue Tests grün.
- [ ] 1.3 Tests + ruff laufen lassen, dann Commit, z. B.
  `feat(ui): Über-Dialog mit Version und Pfaden`.

## 2. AppBar-Anbindung

- [ ] 2.1 `epuby/ui/app.py`: Info-`IconButton` neben dem Theme-Schalter, der
  den Dialog öffnet (`page.open`/`page.update`). Verifikation: Import-Smoke,
  bestehende UI-Smoke-Tests unverändert grün.
- [ ] 2.2 UI-Smoke-Test für den Dialog über Stub-Page ergänzen (Dialog öffnet,
  enthält App-Version und Pfade). Verifikation: Test grün.
- [ ] 2.3 Tests + ruff laufen lassen, dann Commit, z. B.
  `feat(ui): Info-Button in der AppBar`.

## 3. Dokumentation und Abschluss

- [ ] 3.1 `todos.md` 22 auf `[x]` mit Zusammenfassung; `KONZEPT.md`-Stand
  (About-Dialog) ergänzen.
- [ ] 3.2 Gesamtlauf `.venv/bin/python -m unittest discover -s tests` + ruff;
  danach Commit, z. B. `docs: Todo 22 abgeschlossen - About-Dialog`.
