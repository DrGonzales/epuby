#!/usr/bin/env python3
"""Deprecated: Kompatibilitäts-Shim für den alten Prototyp-Einstieg.

Bitte `epuby.py` bzw. `epuby` (oder `python -m epuby`) verwenden.
Dieses Shim bleibt übergangsweise bestehen und wird später entfernt.
"""

from epuby.ui.app import main, run  # noqa: F401

if __name__ == "__main__":
    run()
