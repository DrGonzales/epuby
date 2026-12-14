# Tasks: add-reader-zen

## 1. ReaderView: Zen-Zustand und Umschalten

- [x] 1.1 `ReaderView` um `state["zen"]` erweitern, einen Einstiegs-Button in die AppBar-Actions einbauen und `_enter_zen()`/`_exit_zen()` implementieren: `page.appbar` aus-/einblenden, Werkzeugleiste und Trennlinie über `visible` steuern. Verifikation: UI-Smoke prüft AppBar-Referenz und Sichtbarkeits-Flags.
- [x] 1.2 Vollbild best-effort umsetzen: vorherigen Wert von `page.window.full_screen` merken, beim Eintritt auf `True` setzen, beim Austritt wiederherstellen und `page.update()` aufrufen; fehlendes Fenster in Stub-Pages tolerieren. Verifikation: Tests für vorher inaktives und bereits aktives Vollbild.
- [x] 1.3 Lesefläche in einen `ft.Stack` mit schwebender Ausstiegs-Schaltfläche (nur im Zen sichtbar) legen und Escape über den für die Lebensdauer der View gesetzten `page.on_keyboard_event` behandeln (der `ft.KeyboardListener` brach in Flet 1.1.4 das Layout); beim Eintritt Snack-Hinweis zeigen und die Palette auf die Schaltfläche anwenden. Verifikation: Smoke-Test prüft Sichtbarkeit, Escape löst Austritt aus, Farben sind gesetzt.
- [x] 1.4 `close()` im Zen-Modus defensiv zuerst `_exit_zen()` ausführen lassen, bevor Position gespeichert und `on_close()` gerufen wird. Verifikation: Test mit aktivem Zen und `close()` prüft Vollbild, AppBar und Werkzeugleiste.
- [x] 1.5 Tests und ruff grün (`unittest discover`, `ruff check .`, `ruff format --check .`).

## 2. UI-Smoke und Abschluss

- [x] 2.1 Stub-Page in `tests/test_ui_smoke.py` um `window` mit `full_screen` erweitern und Tests für Eintritt, Austritt, vorher aktives Vollbild, `close()` aus Zen und einen frisch geöffneten Reader ergänzen. Verifikation: `.venv/bin/python -m unittest discover -s tests` grün.
- [x] 2.2 Manueller GUI-Smoke mit temporärer Config: Eintritt über die Kopfleiste, Vollbild prüfen, scrollen, Escape und schwebende Schaltfläche, Zurück zur Bibliothek, Reader erneut öffnen. Verifikation: beobachtetes Verhalten im Abschlussbericht festhalten.
- [x] 2.3 `todos.md` 18 (Reader-Teil erledigt, Bibliotheks-Teil offen), `KONZEPT.md` §10 und `README.md` auf den neuen Stand bringen. Verifikation: Doku nennt Zen-Modus und die verbleibende Bibliotheks-Erweiterung.
- [x] 2.4 Gesamtlauf: alle Tests grün, `ruff check .` und `ruff format --check .` sauber. Verifikation: Befehle ausführen und Ausgabe prüfen.
- [x] 2.5 Commit nach Konvention (z. B. `feat(reader): Zen-Modus mit Vollbild`). Verifikation: `git log -1` zeigt den Commit.
