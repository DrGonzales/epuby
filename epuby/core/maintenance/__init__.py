"""Framework-freie Wartung: Bestandsaufnahme und sichere Bereinigung.

Die Vorschau (``scan_maintenance``) liest ausschließlich Dateisystem und eine
übergebene DB-Momentaufnahme; sie verändert nichts. Aktionen und
``run_maintenance`` öffnen eine eigene ``Library``-Verbindung im aufrufenden
Worker-Thread und räumen nur innerhalb der konfigurierten Ordner auf. Symlinks
werden weder verfolgt noch gelesen oder gelöscht.
"""

from __future__ import annotations

from epuby.core.maintenance.actions import (
    empty_trash,
    remove_orphan_covers,
    remove_stale_reader_caches,
    repair_missing_covers,
    trash_invalid_epubs,
)
from epuby.core.maintenance.models import (
    InvalidEpub,
    MaintenanceFile,
    MaintenanceOptions,
    MaintenanceResult,
    MaintenanceScan,
    MissingArchive,
    MissingCover,
)
from epuby.core.maintenance.runner import run_maintenance
from epuby.core.maintenance.scan import scan_maintenance

__all__ = [
    "InvalidEpub",
    "MaintenanceFile",
    "MaintenanceOptions",
    "MaintenanceResult",
    "MaintenanceScan",
    "MissingArchive",
    "MissingCover",
    "empty_trash",
    "remove_orphan_covers",
    "remove_stale_reader_caches",
    "repair_missing_covers",
    "run_maintenance",
    "scan_maintenance",
    "trash_invalid_epubs",
]
