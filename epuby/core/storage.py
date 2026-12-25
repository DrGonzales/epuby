"""Gemeinsame Ablage-Helfer für Cover-, Reader-Cache- und Archivpfade."""

from __future__ import annotations

import re
from pathlib import Path


def reader_cache_key(
    epub_path: Path,
    size: int | None = None,
    mtime: float | None = None,
) -> str:
    """Cache-Schlüssel aus Dateiname, Größe und mtime (ohne Dateizugriff bei Overrides)."""
    epub_path = Path(epub_path)
    if size is None or mtime is None:
        st = epub_path.stat()
        if size is None:
            size = st.st_size
        if mtime is None:
            mtime = st.st_mtime
    stem = re.sub(r"\W+", "_", epub_path.stem)[:60]
    return f"{stem}_{size}_{int(mtime)}"


def cover_rel_path(file_hash: str, ext: str) -> str:
    """Relativer Cover-Cache-Pfad im Datenordner."""
    return f"covers/{file_hash[:16]}{ext}"


def unique_path(target: Path) -> Path:
    """Hängt bei Namenskollisionen eine Nummer an: name (2).epub."""
    target = Path(target)
    if not target.exists():
        return target
    i = 2
    while True:
        candidate = target.with_name(f"{target.stem} ({i}){target.suffix}")
        if not candidate.exists():
            return candidate
        i += 1
