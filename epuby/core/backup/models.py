"""Datenmodelle und Konstanten für Sicherung und Wiederherstellung."""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

FORMAT_VERSION = 1
MANIFEST_NAME = "epuby-backup.json"
DB_NAME = "library.db"
ARCHIVE_NAME = "archive"
COVERS_NAME = "covers"
CONFIG_NAME = "config.toml"
TRASH_NAME = ".trash"
_KNOWN_TOP_LEVEL = {DB_NAME, MANIFEST_NAME, ARCHIVE_NAME, COVERS_NAME, CONFIG_NAME}


class BackupError(Exception):
    """Sicherung/Restore nicht möglich (ungültige Datei, fehlende DB …)."""


@dataclass
class PreparedRestore:
    """Entpackte, validierte Sicherung in einem temporären Arbeitsordner."""

    work_dir: Path
    db_path: Path
    archive_dir: Path
    covers_dir: Path
    manifest: dict

    def cleanup(self) -> None:
        shutil.rmtree(self.work_dir, ignore_errors=True)
