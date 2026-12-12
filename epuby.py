#!/usr/bin/env python3
"""epuby – App-Starter (Nachfolger von prototype.py).

Start:  python epuby.py   (oder installiert: `epuby` bzw. `python -m epuby`)

Die App lebt in epuby/ui/ (app.py, views/, components/); dieses Skript ist
nur der Repo-Root-Einstiegspunkt. Hinweis: Beim Import gewinnt das Package
epuby/ vor dieser Datei – `import epuby` ist weiterhin das Package.
"""

from epuby.ui.app import main, run  # noqa: F401

if __name__ == "__main__":
    run()
