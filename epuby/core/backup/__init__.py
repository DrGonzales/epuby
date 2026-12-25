"""Backup und Restore als Paket aus Modellen, Manifest, Archiv und Restore."""

from __future__ import annotations

from epuby.core.backup.archive import _extract as _extract
from epuby.core.backup.archive import _iter_files as _iter_files
from epuby.core.backup.archive import _snapshot_db as _snapshot_db
from epuby.core.backup.archive import _validate_db as _validate_db
from epuby.core.backup.archive import _zip_write as _zip_write
from epuby.core.backup.archive import create_backup, prepare_restore
from epuby.core.backup.manifest import inspect_backup, now_iso, read_manifest
from epuby.core.backup.models import (
    ARCHIVE_NAME,
    CONFIG_NAME,
    COVERS_NAME,
    DB_NAME,
    FORMAT_VERSION,
    MANIFEST_NAME,
    TRASH_NAME,
    BackupError,
    PreparedRestore,
)
from epuby.core.backup.restore import _replace_archive as _replace_archive
from epuby.core.backup.restore import _replace_tree as _replace_tree
from epuby.core.backup.restore import apply_restore, restore_backup

_now = now_iso
_read_manifest = read_manifest

__all__ = [
    "ARCHIVE_NAME",
    "CONFIG_NAME",
    "COVERS_NAME",
    "DB_NAME",
    "FORMAT_VERSION",
    "MANIFEST_NAME",
    "TRASH_NAME",
    "BackupError",
    "PreparedRestore",
    "apply_restore",
    "create_backup",
    "inspect_backup",
    "prepare_restore",
    "restore_backup",
]
