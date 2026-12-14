"""Baut die Desktop-App als einzelne ausführbare Datei (PyInstaller via `flet pack`).

Wird von der Release-Pipeline (`.github/workflows/release.yml`) auf Linux und
Windows aufgerufen. Ergebnis: `dist/epuby` bzw. `dist/epuby.exe`.
"""

from __future__ import annotations

import os
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _app_version() -> str:
    try:
        return version("epuby")
    except PackageNotFoundError:
        return "0.1.0"


def main() -> int:
    app_version = _app_version()
    file_version = ".".join((app_version.split(".") + ["0"] * 4)[:4])

    # PyInstaller erwartet plattformabhängig ':' (POSIX) bzw. ';' (Windows).
    # Absolute Quellpfade, weil bei --specpath relative Pfade sonst im
    # Spec-Verzeichnis gesucht würden.
    sep = os.pathsep
    cmd = [
        sys.executable,
        "-m",
        "flet_cli.cli",
        "pack",
        "epuby.py",
        "--name",
        "epuby",
        "--distpath",
        "dist",
        # schema.sql wird zur Laufzeit neben repository.py erwartet.
        "--add-data",
        f"{ROOT / 'epuby' / 'db' / 'schema.sql'}{sep}epuby/db",
        # Jahreszeiten-Bilder für den Splashscreen.
        "--add-data",
        f"{ROOT / 'resources'}{sep}resources",
        # Anwendungs-Icon (Sommer-Bild): .ico für Windows, .png sonst.
        "--icon",
        str(ROOT / "resources" / ("icon.ico" if os.name == "nt" else "icon.png")),
        # Windows-Metadaten (auf Linux/macOS ignoriert).
        "--product-name",
        "epuby",
        "--file-description",
        "EPUB-Bibliotheksverwaltung",
        "--product-version",
        app_version,
        "--file-version",
        file_version,
        "--yes",
        # PyInstaller-Spec nicht ins Repo-Root schreiben (bleibt im Build-Ordner).
        "--",
        "--specpath",
        "build",
    ]
    subprocess.run(cmd, cwd=ROOT, check=True)

    exe = ROOT / "dist" / ("epuby.exe" if os.name == "nt" else "epuby")
    if not exe.is_file():
        print(f"Build-Artefakt nicht gefunden: {exe}", file=sys.stderr)
        return 1
    print(f"Erstellt: {exe} ({exe.stat().st_size / 1024 / 1024:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
