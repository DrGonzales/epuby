"""EPUB-Metadaten und Cover aus dem OPF lesen (nur Standardbibliothek)."""

import logging
import posixpath
import re
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

log = logging.getLogger(__name__)

NS = {
    "dc": "http://purl.org/dc/elements/1.1/",
    "opf": "http://www.idpf.org/2007/opf",
    "cnt": "urn:oasis:names:tc:opendocument:xmlns:container",
}


def find_opf(zf: zipfile.ZipFile) -> str:
    """Ermittelt den Pfad der OPF-Metadatendatei im EPUB."""
    try:
        container = ET.fromstring(zf.read("META-INF/container.xml"))
        for rf in container.iter(f"{{{NS['cnt']}}}rootfile"):
            path = rf.get("full-path")
            if path:
                return path
    except KeyError:
        pass
    # Fallback: erste .opf-Datei im ZIP
    for name in zf.namelist():
        if name.lower().endswith(".opf"):
            return name
    raise ValueError("Keine OPF-Metadatendatei im EPUB gefunden")


def dc_texts(md: ET.Element, tag: str) -> list[str]:
    return [el.text.strip() for el in md.findall(f"dc:{tag}", NS) if el.text and el.text.strip()]


def read_metadata(epub_path: Path) -> dict:
    """Liest die Dublin-Core-Metadaten aus dem OPF des EPUB."""
    with zipfile.ZipFile(epub_path) as zf:
        root = ET.fromstring(zf.read(find_opf(zf)))

    md = root.find("opf:metadata", NS)
    if md is None:
        raise ValueError("Kein <metadata>-Block im OPF gefunden")

    identifiers = []
    for el in md.findall("dc:identifier", NS):
        if not el.text or not el.text.strip():
            continue
        value = el.text.strip()
        scheme = el.get(f"{{{NS['opf']}}}scheme", "")
        if not scheme and re.search(r"(?:isbn[:\s-]*)?(97[89][-\s]?)?\d{9}[\dxX]", value, re.I):
            scheme = "ISBN"
        identifiers.append({"scheme": scheme or "identifier", "value": value})

    creators = md.findall("dc:creator", NS)
    authors = [el.text.strip() for el in creators if el.text and el.text.strip()]
    author_sort = ""
    for el in creators:
        file_as = el.get(f"{{{NS['opf']}}}file-as")
        if file_as:
            author_sort = file_as.strip()
            break

    return {
        "title": " / ".join(dc_texts(md, "title")),
        "authors": authors,
        "author_sort": author_sort,
        "language": dc_texts(md, "language"),
        "publisher": dc_texts(md, "publisher"),
        "date": dc_texts(md, "date"),
        "identifiers": identifiers,
        "subjects": dc_texts(md, "subject"),
        "description": dc_texts(md, "description"),
        "contributors": dc_texts(md, "contributor"),
        "source": dc_texts(md, "source"),
        "rights": dc_texts(md, "rights"),
    }


def extract_cover(epub_path: Path) -> bytes | None:
    """Holt das Coverbild aus dem EPUB (EPUB3 cover-image / EPUB2 meta cover)."""
    try:
        with zipfile.ZipFile(epub_path) as zf:
            opf_path = find_opf(zf)
            root = ET.fromstring(zf.read(opf_path))
            manifest = root.find("opf:manifest", NS)
            if manifest is None:
                return None
            href = None
            # EPUB3
            for item in manifest.findall("opf:item", NS):
                if "cover-image" in (item.get("properties") or ""):
                    href = item.get("href")
                    break
            # EPUB2: <meta name="cover" content="ID"/>
            if not href:
                md = root.find("opf:metadata", NS)
                cover_id = None
                if md is not None:
                    for meta in md.findall("opf:meta", NS):
                        if meta.get("name") == "cover":
                            cover_id = meta.get("content")
                if cover_id:
                    for item in manifest.findall("opf:item", NS):
                        if item.get("id") == cover_id:
                            href = item.get("href")
                            break
            # Fallback: Bild-Item mit "cover" in ID/Href
            if not href:
                for item in manifest.findall("opf:item", NS):
                    if (item.get("media-type") or "").startswith("image/") and "cover" in (
                        item.get("id", "") + item.get("href", "")
                    ).lower():
                        href = item.get("href")
                        break
            if not href:
                return None
            full = posixpath.normpath(
                posixpath.join(posixpath.dirname(opf_path), urllib.parse.unquote(href))
            )
            return zf.read(full)
    except Exception:
        log.debug("Cover-Extraktion fehlgeschlagen: %s", epub_path, exc_info=True)
        return None


def image_extension(data: bytes) -> str:
    """Bestimmt die Dateiendung anhand der Magic Bytes."""
    if data.startswith(b"\xff\xd8"):
        return ".jpg"
    if data.startswith(b"\x89PNG"):
        return ".png"
    if data.startswith(b"GIF8"):
        return ".gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data.lstrip()[:5] in (b"<?xml", b"<svg "):
        return ".svg"
    return ".img"
