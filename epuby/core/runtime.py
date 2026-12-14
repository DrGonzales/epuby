"""Laufzeit-Umgebung des PyInstaller-Pakets (frozen app).

PyInstaller setzt ``LD_LIBRARY_PATH`` auf das Bundle-Verzeichnis; Kindprozesse
erben das. Der Flet-Desktop-Client muss aber mit den System-Libraries laufen
(siehe ``restore_system_library_path``).
"""

from __future__ import annotations

import os
from collections.abc import MutableMapping


def restore_system_library_path(env: MutableMapping[str, str], bundle_dir: str | None) -> None:
    """Stellt das originale ``LD_LIBRARY_PATH`` für Kindprozesse wieder her.

    PyInstaller setzt ``LD_LIBRARY_PATH`` auf das Entpack-Verzeichnis
    (``sys._MEIPASS``) und sichert einen vorhandenen Originalwert in
    ``LD_LIBRARY_PATH_ORIG``. ``flet_desktop`` vererbt die Umgebung unverändert
    an den Flutter-Client: Mit dem Bundle-Pfad lädt dieser die gebündelte,
    ältere ``libstdc++`` statt der System-Version. Auf neueren Distributionen
    scheitert daran Mesa/EGL (``No provider of eglGetPlatformDisplayEXT
    found``), weil z. B. libLLVM ein neueres GLIBCXX verlangt.

    Die App selbst ist davon nicht betroffen (ihre Libraries sind bereits
    geladen bzw. über RPATH gebunden). ``bundle_dir=None`` (nicht frozen) und
    ein fremder ``LD_LIBRARY_PATH`` lassen die Umgebung unverändert.
    """
    if not bundle_dir:
        return
    current = env.get("LD_LIBRARY_PATH", "")
    if bundle_dir not in current.split(os.pathsep):
        return  # nicht von PyInstaller gesetzt – nichts tun
    original = env.pop("LD_LIBRARY_PATH_ORIG", None)
    if original is None:
        env.pop("LD_LIBRARY_PATH", None)
    else:
        env["LD_LIBRARY_PATH"] = original
