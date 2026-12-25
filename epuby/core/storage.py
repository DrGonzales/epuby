"""Gemeinsame Ablage-Helfer für Cover-, Reader-Cache- und Archivpfade."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path


def sha256_of(path: Path) -> str:
    """SHA-256 einer Datei, blockweise gelesen (auch für große EPUBs)."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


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


def safe_cover_path(data_dir: Path, cover_rel: str) -> Path | None:
    """Liefert einen sicheren Cover-Pfad innerhalb von ``data_dir/covers``.

    Lehnt leere, absolute oder ausbrechende Pfade, Symlinks (auch den
    Cover-Ordner selbst) und Nicht-Dateien ab.
    """
    if not cover_rel:
        return None
    data_dir = Path(data_dir)
    rel = Path(cover_rel)
    if rel.is_absolute() or ".." in rel.parts:
        return None
    covers_root = data_dir / "covers"
    target = data_dir / rel
    try:
        if covers_root.is_symlink() or target.is_symlink():
            return None
        root = covers_root.resolve()
        parent = target.parent.resolve()
        if parent != root and root not in parent.parents:
            return None
        if target.exists() and not target.is_file():
            return None
    except OSError:
        return None
    return target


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
