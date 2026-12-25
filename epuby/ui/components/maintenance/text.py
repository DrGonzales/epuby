"""Formatierung von Scan-Details und Wartungsberichten."""

from __future__ import annotations

from epuby.core.maintenance import MaintenanceResult, MaintenanceScan


def format_size(size: int) -> str:
    """Größe in KB/MB wie in der App üblich."""
    if size >= 1_000_000:
        return f"{size / 1_000_000:.1f} MB"
    return f"{max(1, round(size / 1000))} KB"


def _limited(items: list[str], limit: int = 5) -> list[str]:
    if len(items) <= limit:
        return items
    return [*items[:limit], f"… und {len(items) - limit} weitere"]


def scan_details(scan: MaintenanceScan) -> list[tuple[str, str]]:
    """Detailzeilen unter den Hauptkategorien (Drift, defekte EPUBs)."""
    details: list[tuple[str, str]] = []
    if scan.missing_archive:
        lines = _limited(
            [
                f"Fehlende Archivdatei: {item.file_path or '–'} ({item.title})"
                for item in scan.missing_archive
            ]
        )
        details.extend(("missing_archive", line) for line in lines)
    if scan.unindexed_epubs:
        lines = _limited([f"Unindiziertes EPUB: {item.rel}" for item in scan.unindexed_epubs])
        details.extend(("unindexed", line) for line in lines)
    if scan.invalid_epubs:
        lines = _limited(
            [f"Defektes EPUB: {item.rel} – {item.reason}" for item in scan.invalid_epubs]
        )
        details.extend(("invalid", line) for line in lines)
    return details


def result_lines(result: MaintenanceResult) -> list[str]:
    """Zusammenfassung des Wartungsberichts (Anzahl und Bytes je Kategorie)."""
    lines: list[str] = []
    if result.orphan_covers_removed:
        lines.append(
            f"Verwaiste Cover entfernt: {result.orphan_covers_removed} "
            f"({format_size(result.orphan_cover_bytes)})"
        )
    if result.stale_caches_removed:
        lines.append(
            f"Veraltete Reader-Caches entfernt: {result.stale_caches_removed} "
            f"({format_size(result.stale_cache_bytes)})"
        )
    if result.covers_repaired:
        lines.append(f"Fehlende Cover neu erzeugt: {result.covers_repaired}")
    lines.extend(_sync_lines(result))
    if result.invalid_epubs_moved:
        lines.append(
            f"Defekte EPUBs in den Papierkorb verschoben: "
            f"{result.invalid_epubs_moved} ({format_size(result.invalid_epub_bytes)})"
        )
    if result.trash_files_removed:
        lines.append(
            f"Papierkorb geleert: {result.trash_files_removed} Dateien "
            f"({format_size(result.trash_bytes_freed)})"
        )
    if result.freed_bytes:
        lines.append(f"Insgesamt freigegeben: {format_size(result.freed_bytes)}")
    if not lines and not result.errors:
        lines.append("Keine Änderungen vorgenommen.")
    return lines


def _sync_lines(result: MaintenanceResult) -> list[str]:
    if not result.sync:
        return []
    stats = result.sync
    if not any(
        stats.get(key, 0) for key in ("added", "updated", "removed", "failed", "covers_repaired")
    ):
        return []
    parts = [
        f"{stats.get('added', 0)} neu",
        f"{stats.get('updated', 0)} aktualisiert",
        f"{stats.get('removed', 0)} entfernt",
        f"{stats.get('unchanged', 0)} unverändert",
    ]
    if stats.get("failed", 0):
        parts.append(f"{stats['failed']} fehlgeschlagen")
    return ["Abgleich: " + ", ".join(parts)]
