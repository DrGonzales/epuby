#!/usr/bin/env python3
"""Kopiert EPUB-Dateien aus import/ nach archive/ und benennt sie nach Titel und Autor.

Der neue Dateiname hat das Format "Titel - Autor.epub". Alle Metadaten jeder
Datei werden zusaetzlich als Liste in metadata.json gespeichert.

Verwendet nur die Python-Standardbibliothek. Die Kernlogik liegt in epuby/core.

Aufruf:
    python3 import_epubs.py [--dry-run]
    python3 import_epubs.py --import-dir PFAD --archive-dir PFAD --json PFAD

Ohne --archive-dir wird das Archiv aus der Konfiguration genommen
(epuby/core/config.py, Default ~/epuby/archive).
"""

import argparse
import json
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from epuby.core.epub import NS, find_opf, read_metadata  # noqa: F401 (Kompatibilität)
from epuby.core.naming import build_filename, sanitize_filename  # noqa: F401


def unique_path(target: Path) -> Path:
    """Haengt bei Namenskollisionen eine Nummer an: Titel - Autor (2).epub."""
    if not target.exists():
        return target
    i = 2
    while True:
        candidate = target.with_name(f"{target.stem} ({i}){target.suffix}")
        if not candidate.exists():
            return candidate
        i += 1


def load_records(json_path: Path) -> list[dict]:
    if json_path.exists():
        with json_path.open(encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
    return []


def main() -> int:
    base = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--import-dir", type=Path, default=base / "import")
    parser.add_argument(
        "--archive-dir", type=Path, default=None, help="Zielordner (Default: aus der Konfiguration)"
    )
    parser.add_argument("--json", type=Path, default=base / "metadata.json")
    parser.add_argument(
        "--dry-run", action="store_true", help="Nur anzeigen, was kopiert wuerde; nichts schreiben"
    )
    args = parser.parse_args()

    if args.archive_dir is None:
        from epuby.core.config import load_config, migrate_legacy_data

        cfg = load_config()
        if not args.dry_run:
            migrate_legacy_data(cfg)
        args.archive_dir = cfg.archive_dir

    if not args.import_dir.is_dir():
        print(f"Fehler: Import-Ordner fehlt: {args.import_dir}", file=sys.stderr)
        return 1

    epubs = sorted(
        p for p in args.import_dir.iterdir() if p.is_file() and p.suffix.lower() == ".epub"
    )
    if not epubs:
        print(f"Keine EPUB-Dateien in {args.import_dir} gefunden.")
        return 0

    args.archive_dir.mkdir(parents=True, exist_ok=True)
    records = load_records(args.json)
    by_original = {r.get("original_filename"): r for r in records}
    copied = skipped = failed = 0

    for epub in epubs:
        try:
            meta = read_metadata(epub)
        except (zipfile.BadZipFile, ValueError, ET.ParseError, KeyError) as exc:
            print(f"FEHLER  {epub.name}: {exc}", file=sys.stderr)
            failed += 1
            continue

        # Bereits importierte Dateien nicht doppelt kopieren
        old = by_original.get(epub.name)
        if old and (args.archive_dir / old["new_filename"]).exists():
            print(f"SKIP    {epub.name} -> {old['new_filename']} (bereits im Archiv)")
            skipped += 1
            continue

        new_name = unique_path(args.archive_dir / build_filename(meta))
        record = {
            "original_filename": epub.name,
            "new_filename": new_name.name,
            **meta,
        }

        if args.dry_run:
            print(f"DRY-RUN {epub.name} -> {new_name.name}")
        else:
            shutil.copy2(epub, new_name)
            print(f"OK      {epub.name} -> {new_name.name}")
            if old:
                records[records.index(old)] = record
            else:
                records.append(record)
            by_original[epub.name] = record
        copied += 1

    if not args.dry_run:
        with args.json.open("w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print(f"\nMetadaten gespeichert: {args.json} ({len(records)} Eintraege)")

    print(f"{copied} kopiert, {skipped} uebersprungen, {failed} fehlerhaft.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
