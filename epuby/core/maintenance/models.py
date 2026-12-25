"""Wertobjekte und Ergebnisse der Bibliothekswartung."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True, slots=True)
class MaintenanceFile:
    """Eine Datei oder ein Cache-Ordner mit Größe für die Vorschau."""

    rel: str
    path: Path
    size: int


@dataclass(frozen=True, slots=True)
class MissingCover:
    book_id: int
    title: str
    file_path: str
    cover_path: str


@dataclass(frozen=True, slots=True)
class MissingArchive:
    book_id: int
    title: str
    file_path: str


@dataclass(frozen=True, slots=True)
class InvalidEpub:
    rel: str
    path: Path
    size: int
    reason: str


@dataclass(slots=True)
class MaintenanceScan:
    """Reine Bestandsaufnahme aller Wartungskategorien."""

    orphan_covers: list[MaintenanceFile] = field(default_factory=list)
    stale_reader_caches: list[MaintenanceFile] = field(default_factory=list)
    missing_covers: list[MissingCover] = field(default_factory=list)
    trash_files: list[MaintenanceFile] = field(default_factory=list)
    missing_archive: list[MissingArchive] = field(default_factory=list)
    unindexed_epubs: list[MaintenanceFile] = field(default_factory=list)
    invalid_epubs: list[InvalidEpub] = field(default_factory=list)

    @property
    def is_clean(self) -> bool:
        return not any(
            (
                self.orphan_covers,
                self.stale_reader_caches,
                self.missing_covers,
                self.trash_files,
                self.missing_archive,
                self.unindexed_epubs,
                self.invalid_epubs,
            )
        )


@dataclass(slots=True)
class MaintenanceOptions:
    """Auswahl der Aktionen; Standard räumt nur Cache-Reste und repariert Cover."""

    clean_covers: bool = True
    clean_reader_caches: bool = True
    repair_covers: bool = True
    sync: bool = True
    empty_trash: bool = False
    trash_invalid: bool = False


@dataclass(slots=True)
class MaintenanceResult:
    orphan_covers_removed: int = 0
    orphan_cover_bytes: int = 0
    stale_caches_removed: int = 0
    stale_cache_bytes: int = 0
    covers_repaired: int = 0
    invalid_epubs_moved: int = 0
    invalid_epub_bytes: int = 0
    trash_files_removed: int = 0
    trash_bytes_freed: int = 0
    sync: dict[str, int] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    library_changed: bool = False

    @property
    def freed_bytes(self) -> int:
        """Nur tatsächlich gelöschte Bytes (verschobene EPUBs zählen nicht)."""
        return self.orphan_cover_bytes + self.stale_cache_bytes + self.trash_bytes_freed
