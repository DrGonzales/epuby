"""Formatierung und Textaufbereitung für den Detail-Dialog."""

from __future__ import annotations

import re
from datetime import datetime, timezone


def format_exported(value: str) -> str:
    """UTC-Zeitstempel aus der DB als lokale Zeit; „–“ wenn nie exportiert."""
    if not value:
        return "–"
    try:
        ts = datetime.fromisoformat(value.replace(" ", "T"))
    except ValueError:
        return value
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return ts.astimezone().strftime("%d.%m.%Y %H:%M")


def plain_description(description: str) -> str:
    """Entfernt HTML-Tags und normalisiert Leerraum der Beschreibung."""
    text = re.sub(r"<[^>]+>", " ", description)
    return re.sub(r"\s+", " ", text).strip()


def export_truncated(text: str, limit: int = 600) -> str:
    """Kürzt lange Beschreibungen für die Detailansicht."""
    return text[:limit] + ("…" if len(text) > limit else "")
