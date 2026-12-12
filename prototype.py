#!/usr/bin/env python3
"""Kompatibilitäts-Shim: Die App lebt jetzt in epuby/ui/ (Todo 3).

Start wie gehabt:  .venv/bin/python prototype.py
Besser:            epuby   (bzw. python -m epuby)
"""

from epuby.ui.app import main, run  # noqa: F401

if __name__ == "__main__":
    run()
