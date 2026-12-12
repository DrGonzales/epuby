"""Dateinamen aus Metadaten erzeugen und bereinigen."""

import re


def sanitize_filename(name: str, max_length: int = 150) -> str:
    """Entfernt Zeichen, die in Dateinamen problematisch sind."""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", name)
    name = re.sub(r"\s+", " ", name).strip(" .")
    if len(name) > max_length:
        name = name[:max_length].rstrip(" .")
    return name or "Unbenannt"


def build_filename(meta: dict) -> str:
    title = meta.get("title") or "Unbekannter Titel"
    authors = ", ".join(meta.get("authors") or []) or "Unbekannter Autor"
    return sanitize_filename(f"{title} - {authors}") + ".epub"
