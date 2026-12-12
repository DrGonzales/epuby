"""Konfiguration: Pfade für Datenbank, Archiv und Export (Todo 4).

Suchreihenfolge der Konfigdatei:
1. Umgebungsvariable ``EPUBY_CONFIG`` (expliziter Pfad)
2. ``<Projekt>/epuby.toml`` – portabler Modus (neben Repo bzw. App)
3. ``~/epuby/config.toml`` – Default

Fehlt die Datei, wird sie mit kommentierten Defaults erzeugt. Relative Pfade
in der Datei gelten relativ zu ihrem Speicherort, ``~`` wird expandiert.
"""

from __future__ import annotations

import logging
import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:  # Python 3.10
    import tomli as tomllib

log = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BASE = Path.home() / "epuby"

DEFAULT_CONFIG_TEMPLATE = """\
# epuby-Konfiguration – Pfade für Datenbank, Archiv und Export.
# Relative Pfade gelten relativ zu dieser Datei, ~ wird expandiert.

[paths]
db = "~/epuby/db"            # library.db, covers/, reader-Cache
archive = "~/epuby/archive"  # EPUB-Sammlung (Quelle der Wahrheit)
export = "~/epuby/export"    # Default-Ziel für Exporte

# Portabler Modus (alles im Projektordner): die Werte oben durch
# relative Pfade ersetzen, z. B. db = "data", archive = "archive".
"""


@dataclass(frozen=True)
class Config:
    """Aufgelöste Pfade der App; ``source`` ist die gelesene Konfigdatei."""

    db_dir: Path
    archive_dir: Path
    export_dir: Path
    source: Path | None = None

    @property
    def db_path(self) -> Path:
        return self.db_dir / "library.db"


def _resolve(raw: str, base: Path) -> Path:
    p = Path(raw).expanduser()
    return p if p.is_absolute() else (base / p).resolve()


def _find_config_file() -> Path:
    env = os.environ.get("EPUBY_CONFIG")
    if env:
        return Path(env).expanduser()
    portable = PROJECT_ROOT / "epuby.toml"
    if portable.is_file():
        return portable
    return DEFAULT_BASE / "config.toml"


def load_config(config_file: Path | None = None) -> Config:
    """Lädt die Konfiguration; erzeugt fehlende Dateien mit Defaults."""
    path = Path(config_file).expanduser() if config_file is not None else _find_config_file()
    values = {
        "db": DEFAULT_BASE / "db",
        "archive": DEFAULT_BASE / "archive",
        "export": DEFAULT_BASE / "export",
    }
    if path.is_file():
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        paths = data.get("paths", {})
        for key in values:
            raw = paths.get(key)
            if raw:
                values[key] = _resolve(str(raw), path.parent)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(DEFAULT_CONFIG_TEMPLATE, encoding="utf-8")
        log.info("Konfiguration angelegt: %s", path)
    return Config(
        db_dir=values["db"],
        archive_dir=values["archive"],
        export_dir=values["export"],
        source=path,
    )


def migrate_legacy_data(cfg: Config) -> dict[str, int]:
    """Verschiebt alte Projektdaten (``data/``, ``archive/``) einmalig an die Konfig-Pfade.

    Nur wenn das Ziel noch keinen eigenen Bestand hat; idempotent.
    Bestände an beiden Orten werden bewusst nicht gemischt (Warnung im Log).
    """
    stats = {"db_moved": 0, "epubs_moved": 0, "skipped": 0}
    legacy_data = PROJECT_ROOT / "data"
    legacy_archive = PROJECT_ROOT / "archive"

    if legacy_data.resolve() != cfg.db_dir.resolve():
        legacy_db = legacy_data / "library.db"
        if legacy_db.exists():
            if not cfg.db_path.exists():
                cfg.db_dir.mkdir(parents=True, exist_ok=True)
                for item in sorted(legacy_data.iterdir()):
                    shutil.move(str(item), str(cfg.db_dir / item.name))
                    stats["db_moved"] += 1
                log.info("Datenordner migriert: %s -> %s", legacy_data, cfg.db_dir)
                if not any(legacy_data.iterdir()):
                    legacy_data.rmdir()
            else:
                log.warning(
                    "DB existiert hier (%s) und dort (%s) – nutze %s, keine Migration",
                    legacy_db,
                    cfg.db_path,
                    cfg.db_dir,
                )
                stats["skipped"] += 1

    if legacy_archive.resolve() != cfg.archive_dir.resolve():
        epubs = sorted(legacy_archive.glob("*.epub")) if legacy_archive.is_dir() else []
        if epubs:
            target_epubs = list(cfg.archive_dir.glob("*.epub")) if cfg.archive_dir.is_dir() else []
            if not target_epubs:
                cfg.archive_dir.mkdir(parents=True, exist_ok=True)
                for p in epubs:
                    shutil.move(str(p), str(cfg.archive_dir / p.name))
                    stats["epubs_moved"] += 1
                log.info("Archiv migriert: %d EPUBs -> %s", len(epubs), cfg.archive_dir)
            else:
                log.warning(
                    "Archiv existiert hier (%s) und dort (%s) – nutze %s, keine Migration",
                    legacy_archive,
                    cfg.archive_dir,
                    cfg.archive_dir,
                )
                stats["skipped"] += 1
    return stats
