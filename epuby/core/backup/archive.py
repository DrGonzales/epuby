"""Sicherung erstellen sowie Restore-Archiv entpacken und validieren."""

from __future__ import annotations

import json
import logging
import os
import shutil
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from pathlib import Path, PurePosixPath

from epuby.core.backup.manifest import now_iso, read_manifest
from epuby.core.backup.models import (
    _KNOWN_TOP_LEVEL,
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
from epuby.core.config import Config
from epuby.core.version import app_version

log = logging.getLogger(__name__)


def _iter_files(root: Path, skip: set[Path] | None = None):
    """Alle Dateien unter ``root``, ohne Papierkorb und ohne Symlinks."""
    if not root.is_dir():
        return
    ignored = {p.resolve() for p in (skip or set())}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if TRASH_NAME in rel.parts or path.is_symlink() or not path.is_file():
            continue
        if path.resolve() in ignored:
            continue
        yield path, rel


def _zip_write(zf: zipfile.ZipFile, path: Path, arcname: str) -> None:
    """EPUBs sind bereits komprimiert – für sie reicht ZIP_STORED."""
    if path.suffix.lower() == ".epub":
        zf.write(path, arcname, compress_type=zipfile.ZIP_STORED)
    else:
        zf.write(path, arcname, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)


def _snapshot_db(source: Path, target: Path) -> int:
    """Schreibt einen konsistenten DB-Snapshot und liefert die Buchanzahl."""
    if not source.is_file():
        raise BackupError(f"Datenbank nicht gefunden: {source}")
    try:
        with (
            closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as src,
            closing(sqlite3.connect(target)) as dst,
        ):
            src.execute("PRAGMA busy_timeout=5000")
            books = int(src.execute("SELECT COUNT(*) FROM books").fetchone()[0])
            src.backup(dst)
    except sqlite3.Error as exc:
        raise BackupError(f"Datenbank konnte nicht gesichert werden: {exc}") from exc
    return books


def create_backup(cfg: Config, target: Path) -> dict:
    """Erstellt eine ZIP-Sicherung; liefert Pfad, Größe und Zähler.

    ``target`` wird bei Bedarf um ``.zip`` ergänzt. Die Datei wird erst am
    Ende atomar an ihren Platz verschoben, ein Abbruch hinterlässt keine
    halbe Sicherung.
    """
    target = Path(target).expanduser()
    if target.suffix.lower() != ".zip":
        target = target.with_name(target.name + ".zip")
    target.parent.mkdir(parents=True, exist_ok=True)
    cfg.db_dir.mkdir(parents=True, exist_ok=True)

    covers = cfg.db_dir / COVERS_NAME
    archive = cfg.archive_dir
    fd, tmp_name = tempfile.mkstemp(prefix=".epuby-backup-", suffix=".tmp", dir=target.parent)
    os.close(fd)
    tmp = Path(tmp_name)
    # Die Sicherung darf sich nicht selbst enthalten (Ziel kann im Archiv liegen).
    skip = {tmp, target}
    if cfg.source:
        skip.add(cfg.source)
    epubs = sum(1 for _, rel in _iter_files(archive, skip=skip) if rel.suffix.lower() == ".epub")
    cover_count = sum(1 for _ in _iter_files(covers, skip=skip))

    try:
        with tempfile.TemporaryDirectory(prefix=".epuby-backup-db-", dir=cfg.db_dir) as db_tmp:
            db_snapshot = Path(db_tmp) / DB_NAME
            books = _snapshot_db(cfg.db_path, db_snapshot)

            manifest = {
                "format": FORMAT_VERSION,
                "created_at": now_iso(),
                "app_version": app_version(),
                "books": books,
                "epubs": epubs,
                "covers": cover_count,
                "config": bool(cfg.source and cfg.source.is_file()),
                "database": DB_NAME,
            }
            with zipfile.ZipFile(tmp, "w") as zf:
                zf.writestr(
                    MANIFEST_NAME,
                    json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                    compress_type=zipfile.ZIP_DEFLATED,
                )
                _zip_write(zf, db_snapshot, DB_NAME)
                for path, rel in _iter_files(covers, skip=skip):
                    _zip_write(zf, path, f"{COVERS_NAME}/{rel.as_posix()}")
                for path, rel in _iter_files(archive, skip=skip):
                    _zip_write(zf, path, f"{ARCHIVE_NAME}/{rel.as_posix()}")
                if cfg.source and cfg.source.is_file():
                    _zip_write(zf, cfg.source, CONFIG_NAME)
        os.replace(tmp, target)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise

    size = target.stat().st_size
    log.info("Sicherung erstellt: %s (%d Bücher, %d Bytes)", target, books, size)
    return {
        "path": target,
        "size": size,
        "books": books,
        "epubs": epubs,
        "covers": cover_count,
    }


def _extract(zf: zipfile.ZipFile, target: Path) -> None:
    """Entpackt nur bekannte Pfade und wehrt Pfad-Ausbrüche ab."""
    for info in zf.infolist():
        if info.is_dir():
            continue
        name = info.filename
        pure = PurePosixPath(name)
        if pure.is_absolute() or ".." in pure.parts or not pure.parts:
            raise BackupError(f"Ungültiger Pfad in der Sicherung: {name}")
        if pure.parts[0] not in _KNOWN_TOP_LEVEL:
            log.warning("Unbekannter Eintrag in Sicherung ignoriert: %s", name)
            continue
        if TRASH_NAME in pure.parts:
            log.warning("Papierkorb-Eintrag in Sicherung ignoriert: %s", name)
            continue
        if pure.parts[0] == MANIFEST_NAME:
            continue
        dest = target / pure
        dest.parent.mkdir(parents=True, exist_ok=True)
        with zf.open(info) as src, dest.open("wb") as out:
            shutil.copyfileobj(src, out)
    # Leere Ordner sind in ZIPs nicht abbildbar – für den Restore anlegen.
    (target / ARCHIVE_NAME).mkdir(parents=True, exist_ok=True)
    (target / COVERS_NAME).mkdir(parents=True, exist_ok=True)


def _validate_db(db_path: Path) -> None:
    if not db_path.is_file():
        raise BackupError("Sicherung enthält keine library.db")
    try:
        with closing(sqlite3.connect(db_path)) as con:
            check = con.execute("PRAGMA integrity_check").fetchone()
            if not check or check[0] != "ok":
                raise BackupError(f"Datenbank in der Sicherung ist beschädigt: {check}")
            tables = {
                row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")
            }
            if "books" not in tables:
                raise BackupError("Datenbank in der Sicherung hat kein epuby-Schema")
    except sqlite3.Error as exc:
        raise BackupError(f"Datenbank in der Sicherung ist unlesbar: {exc}") from exc


def prepare_restore(source: Path, work_dir: Path) -> PreparedRestore:
    """Entpackt und validiert eine Sicherung, ohne die App-Daten zu ändern."""
    source = Path(source).expanduser()
    if not source.is_file():
        raise BackupError(f"Sicherung nicht gefunden: {source}")
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=".epuby-restore-", dir=work_dir))
    try:
        try:
            with zipfile.ZipFile(source) as zf:
                manifest = read_manifest(zf)
                _extract(zf, tmp)
        except zipfile.BadZipFile as exc:
            raise BackupError("Datei ist keine gültige ZIP-Sicherung") from exc
        db_path = tmp / DB_NAME
        _validate_db(db_path)
        return PreparedRestore(
            work_dir=tmp,
            db_path=db_path,
            archive_dir=tmp / ARCHIVE_NAME,
            covers_dir=tmp / COVERS_NAME,
            manifest=manifest,
        )
    except Exception:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
