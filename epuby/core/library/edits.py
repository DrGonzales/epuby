"""Gruppenbearbeitung von Serie, Tags und Autor:innen in der Bibliothek."""

from __future__ import annotations

from typing import TYPE_CHECKING

from epuby.core.authors import append_authors, dedupe_authors, updated_author_sort

if TYPE_CHECKING:
    from epuby.core.library.service import Library


def save_edits_many(
    lib: Library,
    ids: list[int],
    series: str | None = None,
    tags: list[str] | None = None,
    authors: list[str] | None = None,
    replace_authors: bool = False,
) -> int:
    """Setzt Serie/Tags und Autor:innen für mehrere Bücher.

    Nur ausgefüllte Felder wirken; leere/None-Felder lassen bestehende Werte
    unverändert. Tags werden ersetzt, Autor:innen standardmäßig ohne Dubletten
    hinzugefügt oder mit ``replace_authors`` ersetzt. Liefert die Anzahl
    tatsächlich geänderter Bücher.
    """
    series_value = series.strip() if series is not None and series.strip() else None
    tags_value = _clean_tags(tags)
    authors_value = _clean_authors(authors)
    if series_value is None and tags_value is None and authors_value is None:
        return 0
    return _update_many(lib, ids, series_value, tags_value, authors_value, replace_authors)


def _clean_tags(tags: list[str] | None) -> list[str] | None:
    if not tags:
        return None
    cleaned = [tag.strip() for tag in tags if tag.strip()]
    return cleaned or None


def _clean_authors(authors: list[str] | None) -> list[str] | None:
    if authors is None:
        return None
    cleaned = dedupe_authors(authors)
    return cleaned or None


def _update_many(
    lib: Library,
    ids: list[int],
    series: str | None,
    tags: list[str] | None,
    authors: list[str] | None,
    replace_authors: bool,
) -> int:
    changed = 0
    for book_id in ids:
        current = lib.repo.get_book(book_id)
        if not current:
            continue
        fields: dict = {}
        if series is not None and current["series"] != series:
            fields["series"] = series
        if tags is not None and current["tags"] != tags:
            fields["tags"] = tags
        if authors is not None:
            old_authors = current["authors"] or []
            new_authors = list(authors) if replace_authors else append_authors(old_authors, authors)
            if new_authors != old_authors:
                fields["authors"] = new_authors
                fields["author_sort"] = updated_author_sort(
                    old_authors, current["author_sort"] or "", new_authors
                )
        if fields:
            lib.repo.update_book(book_id, **fields)
            changed += 1
    return changed
