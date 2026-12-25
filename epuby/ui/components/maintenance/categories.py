"""Kategorien und Auswahlregeln der Wartungsvorschau."""

from __future__ import annotations

from epuby.core.maintenance import MaintenanceOptions, MaintenanceScan

CATEGORY_KEYS = (
    "orphan_covers",
    "stale_caches",
    "missing_covers",
    "sync",
    "empty_trash",
    "trash_invalid",
)


def available_categories(scan: MaintenanceScan) -> set[str]:
    """Alle Kategorien, für die der Scan tatsächlich Befunde enthält."""
    available: set[str] = set()
    if scan.orphan_covers:
        available.add("orphan_covers")
    if scan.stale_reader_caches:
        available.add("stale_caches")
    if scan.missing_covers:
        available.add("missing_covers")
    if scan.missing_archive or scan.unindexed_epubs:
        available.add("sync")
    if scan.trash_files:
        available.add("empty_trash")
    if scan.invalid_epubs:
        available.add("trash_invalid")
    return available


def default_selection(scan: MaintenanceScan) -> dict[str, bool]:
    """Standard: Reste entfernen und Cover reparieren; Destruktives bleibt aus."""
    available = available_categories(scan)
    return {
        "orphan_covers": "orphan_covers" in available,
        "stale_caches": "stale_caches" in available,
        "missing_covers": "missing_covers" in available,
        "sync": "sync" in available,
        "empty_trash": False,
        "trash_invalid": False,
    }


def options_from_selection(
    selection: dict[str, bool], available: set[str] | None = None
) -> MaintenanceOptions:
    def chosen(key: str) -> bool:
        if available is not None and key not in available:
            return False
        return bool(selection.get(key))

    return MaintenanceOptions(
        clean_covers=chosen("orphan_covers"),
        clean_reader_caches=chosen("stale_caches"),
        repair_covers=chosen("missing_covers"),
        sync=chosen("sync"),
        empty_trash=chosen("empty_trash"),
        trash_invalid=chosen("trash_invalid"),
    )


def needs_extra_confirmation(options: MaintenanceOptions) -> bool:
    return bool(options.empty_trash or options.trash_invalid)
