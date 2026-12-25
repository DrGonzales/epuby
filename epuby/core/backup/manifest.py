"""Manifest einer Sicherung: Erzeugen, Lesen und Prüfen ohne Datenzugriff."""

from __future__ import annotations

import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from epuby.core.backup.models import (
    DB_NAME,
    FORMAT_VERSION,
    MANIFEST_NAME,
    BackupError,
)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def read_manifest(zf: zipfile.ZipFile) -> dict:
    try:
        raw = zf.read(MANIFEST_NAME)
    except KeyError as exc:
        raise BackupError("Keine epuby-Sicherung: Manifest fehlt") from exc
    try:
        manifest = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BackupError(f"Manifest ist beschädigt: {exc}") from exc
    if not isinstance(manifest, dict) or manifest.get("format") != FORMAT_VERSION:
        raise BackupError("Nicht unterstütztes Sicherungsformat")
    if manifest.get("database", DB_NAME) != DB_NAME:
        raise BackupError("Manifest nennt eine unbekannte Datenbank")
    return manifest


def inspect_backup(source: Path) -> dict:
    """Liest das Manifest einer Sicherung, ohne Daten anzufassen."""
    source = Path(source).expanduser()
    if not source.is_file():
        raise BackupError(f"Sicherung nicht gefunden: {source}")
    try:
        with zipfile.ZipFile(source) as zf:
            return read_manifest(zf)
    except zipfile.BadZipFile as exc:
        raise BackupError("Datei ist keine gültige ZIP-Sicherung") from exc
