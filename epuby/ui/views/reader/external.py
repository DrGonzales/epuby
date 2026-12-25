"""Öffnen des EPUBs im externen Standard-Reader."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def open_external(path: Path) -> None:
    """Öffnet das EPUB im externen Standard-Reader (volles Original-Layout)."""
    if sys.platform == "win32":
        os.startfile(str(path))  # noqa: S606
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])
