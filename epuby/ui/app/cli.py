"""CLI-Start der App sowie ``-backup``/``-restore`` ohne GUI."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

import flet as ft

from epuby.core.backup import BackupError, create_backup, restore_backup
from epuby.core.config import load_config
from epuby.core.runtime import restore_system_library_path
from epuby.ui.app.application import main
from epuby.ui.app.formatting import format_size


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="epuby",
        description="EPUB-Bibliothek verwalten; ohne Optionen startet die Desktop-App.",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "-backup",
        "--backup",
        metavar="DATEI",
        type=Path,
        help="ZIP-Sicherung erstellen (ohne GUI), z. B. -backup ~/epuby/backup.zip",
    )
    group.add_argument(
        "-restore",
        "--restore",
        metavar="DATEI",
        type=Path,
        help="ZIP-Sicherung wiederherstellen (App vorher schließen)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="vorhandene Zieldatei bei -backup überschreiben",
    )
    return parser.parse_args(argv)


def _print_backup(result: dict) -> None:
    print(
        f"Sicherung erstellt: {result['path']} "
        f"({result['books']} Bücher, {result['epubs']} EPUBs, "
        f"{result['covers']} Cover, {format_size(result['size'])})"
    )


def run(argv: list[str] | None = None) -> None:
    """Startet die Desktop-App oder führt ``-backup``/``-restore`` aus."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    # Frozen app: gebündelte Libraries nicht an den Flet-Client vererben,
    # sonst nutzt er die alte libstdc++ statt der System-Version (EGL-Fehler).
    restore_system_library_path(os.environ, getattr(sys, "_MEIPASS", None))
    args = _parse_args(argv)
    cfg = load_config()

    if args.backup:
        target = args.backup.expanduser()
        if target.suffix.lower() != ".zip":
            target = target.with_name(target.name + ".zip")
        if target.is_dir():
            raise SystemExit(f"Fehler: {target} ist ein Ordner")
        if target.exists() and not args.force:
            raise SystemExit(f"Fehler: {target} existiert bereits (--force zum Überschreiben)")
        try:
            result = create_backup(cfg, target)
        except (BackupError, OSError) as exc:
            raise SystemExit(f"Fehler: {exc}") from exc
        _print_backup(result)
        return

    if args.restore:
        try:
            result = restore_backup(cfg, args.restore)
        except (BackupError, OSError) as exc:
            raise SystemExit(f"Fehler: {exc}") from exc
        print(
            f"Wiederhergestellt: {result['books']} Bücher, "
            f"{result['epubs']} EPUBs, {result['covers']} Cover"
        )
        if result["config_in_backup"]:
            print("Hinweis: Die Konfiguration aus der Sicherung wurde nicht übernommen.")
        return

    cfg.db_dir.mkdir(parents=True, exist_ok=True)
    ft.run(main, assets_dir=str(cfg.db_dir))
