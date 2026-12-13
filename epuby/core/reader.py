"""EPUB-Lesemodus: Kapitel in Lesereihenfolge (Spine) als Markdown aufbereiten.

Flets Markdown-Control rendert den Text (Dark-Mode-fähig, skalierbare Schrift).
Das EPUB wird einmalig nach data/reader/<hash>/ extrahiert; Bilder werden auf
Asset-Pfade umgeschrieben. Für volles CSS-Layout: externer Reader (Fallback).
"""

import posixpath
import re
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path

from bs4 import BeautifulSoup
from markdownify import markdownify

from epuby.core.epub import NS, find_opf

XHTML_NS = "http://www.w3.org/1999/xhtml"
EPUB_NS = "http://www.idpf.org/2007/ops"
NCX_NS = "http://www.daisy.org/z3986/2005/ncx/"

# Führende Kapitel mit diesen (normalisierten) Titeln gelten als Frontmatter.
_FRONTMATTER_EXACT = {
    "cover",
    "titel",
    "title",
    "inhalt",
    "contents",
    "impressum",
    "imprint",
    "copyright",
    "urheberrecht",
    "disclaimer",
    "newsletter",
    "mailingliste",
}
_FRONTMATTER_PREFIX = (
    "inhaltsverzeichnis",
    "rechtlichehinweise",
    "titelseite",
    "titelblatt",
    "impressum",
    "copyright",
    "urheberrecht",
)


def _is_frontmatter(title: str) -> bool:
    """Erkennt typische Frontmatter-Titel (Cover, Impressum, Inhalt …)."""
    norm = re.sub(r"[\W_]+", "", title.casefold())
    return norm in _FRONTMATTER_EXACT or norm.startswith(_FRONTMATTER_PREFIX)


@dataclass
class Chapter:
    index: int
    title: str
    href: str  # Pfad im EPUB (relativ zum ZIP-Root)


def _norm(base_dir: str, href: str) -> str:
    href = urllib.parse.unquote(href.split("#", 1)[0])
    return posixpath.normpath(posixpath.join(base_dir, href))


class EpubReader:
    """Liest ein EPUB und stellt Kapitel als Markdown bereit."""

    def __init__(self, epub_path: Path, cache_root: Path) -> None:
        self.epub_path = Path(epub_path)
        with zipfile.ZipFile(self.epub_path) as zf:
            opf_path = find_opf(zf)
            self.opf_dir = posixpath.dirname(opf_path)
            root = ET.fromstring(zf.read(opf_path))
            manifest = {
                i.get("id"): (i.get("href"), i.get("properties") or "", i.get("media-type") or "")
                for i in root.find("opf:manifest", NS)
            }
            spine = root.find("opf:spine", NS)
            self.chapters: list[Chapter] = []
            for i, ref in enumerate(spine.findall("opf:itemref", NS)):
                item = manifest.get(ref.get("idref"))
                if not item:
                    continue
                href = _norm(self.opf_dir, item[0])
                self.chapters.append(Chapter(i, f"Kapitel {i + 1}", href))
            toc = self._read_toc(zf, root, manifest, spine)
            for ch in self.chapters:
                if ch.href in toc:
                    ch.title = toc[ch.href]

        # Einmalig extrahieren; Key enthält Größe/mtime, damit Änderungen neu laden
        st = self.epub_path.stat()
        key = re.sub(r"\W+", "_", self.epub_path.stem)[:60] + f"_{st.st_size}_{int(st.st_mtime)}"
        self.extract_dir = Path(cache_root) / "reader" / key
        self.asset_prefix = f"reader/{key}"
        if not self.extract_dir.exists():
            with zipfile.ZipFile(self.epub_path) as zf:
                for info in zf.infolist():
                    name = info.filename
                    if name.startswith("/") or ".." in name.split("/"):
                        continue  # Zip-Slip-Schutz
                    zf.extract(info, self.extract_dir)
        self._md_cache: dict[int, str] = {}

    def _read_toc(
        self,
        zf: zipfile.ZipFile,
        root: ET.Element,
        manifest: dict[str, tuple[str, str, str]],
        spine: ET.Element,
    ) -> dict[str, str]:
        """Kapiteltitel aus EPUB3-Nav-Dokument oder EPUB2-NCX lesen."""
        toc: dict[str, str] = {}
        # EPUB3: <item properties="nav">
        for href, props, _ in manifest.values():
            if "nav" in props.split():
                try:
                    nav_root = ET.fromstring(zf.read(_norm(self.opf_dir, href)))
                    for nav in nav_root.iter(f"{{{XHTML_NS}}}nav"):
                        if nav.get(f"{{{EPUB_NS}}}type") == "toc":
                            for a in nav.iter(f"{{{XHTML_NS}}}a"):
                                label = "".join(a.itertext()).strip()
                                if a.get("href") and label:
                                    toc[_norm(self.opf_dir, a.get("href"))] = label
                except (KeyError, ET.ParseError):
                    pass
                if toc:
                    return toc
        # EPUB2: NCX über spine@toc
        toc_id = spine.get("toc")
        if toc_id and toc_id in manifest:
            try:
                ncx_href = _norm(self.opf_dir, manifest[toc_id][0])
                ncx = ET.fromstring(zf.read(ncx_href))
                ncx_dir = posixpath.dirname(ncx_href)
                for point in ncx.iter(f"{{{NCX_NS}}}navPoint"):
                    label_el = point.find(f"{{{NCX_NS}}}navLabel/{{{NCX_NS}}}text")
                    content = point.find(f"{{{NCX_NS}}}content")
                    if label_el is not None and label_el.text and content is not None:
                        toc[_norm(ncx_dir, content.get("src", ""))] = label_el.text.strip()
            except (KeyError, ET.ParseError):
                pass
        return toc

    def find_chapter(self, href: str, relative_to: str | None = None) -> int | None:
        """Findet den Kapitel-Index zu einem (internen) Link, z. B. aus dem Inhaltsverzeichnis."""
        if relative_to:
            href = _norm(posixpath.dirname(relative_to), href)
        else:
            href = _norm("", href)
        for ch in self.chapters:
            if ch.href == href:
                return ch.index
        return None

    def first_content_index(self) -> int:
        """Index des ersten Lesetext-Kapitels; überspringt führendes Frontmatter."""
        for pos, ch in enumerate(self.chapters):
            if not _is_frontmatter(ch.title):
                return pos
        return 0

    def chapter_markdown(self, index: int) -> str:
        """Kapitel als Markdown (lazy konvertiert, gecacht)."""
        if index in self._md_cache:
            return self._md_cache[index]
        ch = self.chapters[index]
        file = self.extract_dir / ch.href
        if not file.exists():
            return "*Kapitel nicht gefunden.*"
        html = file.read_text(encoding="utf-8", errors="replace")
        soup = BeautifulSoup(html, "html.parser")
        body = soup.body or soup
        for tag in body.find_all(["script", "style"]):
            tag.decompose()
        # Bilder auf Asset-Pfade umschreiben ( relativ zum Daten-Ordner)
        ch_dir = posixpath.dirname(ch.href)
        for img in body.find_all("img"):
            src = img.get("src")
            if src and not src.startswith(("http://", "https://", "data:")):
                full = _norm(ch_dir, src)
                img["src"] = f"{self.asset_prefix}/{full}"
        md = markdownify(str(body), heading_style="ATX", bullets="-")
        md = re.sub(r"\n{3,}", "\n\n", md).strip()
        self._md_cache[index] = md
        return md
