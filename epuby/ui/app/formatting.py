"""Formatierung von Größen und Zeitstempeln für die App-Oberfläche."""

from __future__ import annotations

from datetime import datetime, timezone


def format_size(size: int) -> str:
    if size >= 1_000_000:
        return f"{size / 1_000_000:.1f} MB"
    return f"{max(1, round(size / 1000))} KB"


def format_backup_time(value: str) -> str:
    try:
        ts = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return value or "–"
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return ts.astimezone().strftime("%d.%m.%Y %H:%M")
