"""Wiederherstellung: Daten atomar ersetzen und Papierkorb erhalten."""

from __future__ import annotations

import logging
import os
import shutil
from pathlib import Path

from epuby.core.backup.archive import prepare_restore
from epuby.core.backup.models import COVERS_NAME, TRASH_NAME, PreparedRestore
from epuby.core.config import Config

log = logging.getLogger(__name__)


def _replace_tree(source: Path, target: Path) -> None:
    """Ersetzt ein Verzeichnis; bei Fehlern wird der alte Stand zurückgeholt."""
    old = target.with_name(target.name + ".epuby-old")
    shutil.rmtree(old, ignore_errors=True)
    had_old = target.exists()
    if had_old:
        os.replace(target, old)
    try:
        shutil.copytree(source, target)
    except Exception:
        shutil.rmtree(target, ignore_errors=True)
        if had_old:
            os.replace(old, target)
        raise
    shutil.rmtree(old, ignore_errors=True)


def _replace_archive(source: Path, target: Path) -> None:
    """Ersetzt das Archiv, behält aber den lokalen Papierkorb ``.trash``."""
    old = target.with_name(target.name + ".epuby-old")
    shutil.rmtree(old, ignore_errors=True)
    had_old = target.exists()
    if had_old:
        os.replace(target, old)
    try:
        shutil.copytree(source, target)
        if had_old and (old / TRASH_NAME).is_dir():
            shutil.move(str(old / TRASH_NAME), str(target / TRASH_NAME))
    except Exception:
        shutil.rmtree(target, ignore_errors=True)
        if had_old:
            os.replace(old, target)
        raise
    shutil.rmtree(old, ignore_errors=True)


def apply_restore(cfg: Config, prepared: PreparedRestore) -> dict:
    """Schreibt eine vorbereitete Sicherung über die aktuellen Daten.

    Die Datenbank muss geschlossen sein (Windows-Dateisperren); die
    Konfiguration wird bewusst nicht überschrieben.
    """
    cfg.db_dir.mkdir(parents=True, exist_ok=True)
    cfg.archive_dir.mkdir(parents=True, exist_ok=True)

    for suffix in ("-wal", "-shm"):
        Path(f"{cfg.db_path}{suffix}").unlink(missing_ok=True)
    os.replace(prepared.db_path, cfg.db_path)

    _replace_tree(prepared.covers_dir, cfg.db_dir / COVERS_NAME)
    _replace_archive(prepared.archive_dir, cfg.archive_dir)

    manifest = prepared.manifest
    log.info(
        "Sicherung wiederhergestellt: %d Bücher, %d EPUBs",
        int(manifest.get("books") or 0),
        int(manifest.get("epubs") or 0),
    )
    return {
        "books": int(manifest.get("books") or 0),
        "epubs": int(manifest.get("epubs") or 0),
        "covers": int(manifest.get("covers") or 0),
        "config_in_backup": bool(manifest.get("config")),
    }


def restore_backup(cfg: Config, source: Path) -> dict:
    """Stellt eine Sicherung wieder her (Datei-API, DB vorher schließen)."""
    prepared = prepare_restore(source, cfg.db_dir)
    try:
        return apply_restore(cfg, prepared)
    finally:
        prepared.cleanup()
