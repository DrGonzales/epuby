"""JSON-Kodierung für die Repository-Felder."""

from __future__ import annotations

import json
import sqlite3

JSON_FIELDS = ("authors", "publisher", "identifiers", "tags")
WRITABLE = (
    "title",
    "sort_title",
    "authors",
    "author_sort",
    "series",
    "series_index",
    "language",
    "publisher",
    "pubdate",
    "identifiers",
    "tags",
    "description",
    "rating",
    "file_path",
    "file_hash",
    "file_size",
    "file_mtime",
    "cover_path",
    "last_exported_at",
)


def decode(row: sqlite3.Row) -> dict:
    data = dict(row)
    for field in JSON_FIELDS:
        try:
            data[field] = json.loads(data.get(field) or "[]")
        except (TypeError, json.JSONDecodeError):
            data[field] = []
    return data


def encode(fields: dict) -> dict:
    out = dict(fields)
    for field in JSON_FIELDS:
        if field in out and not isinstance(out[field], str):
            out[field] = json.dumps(out[field], ensure_ascii=False)
    return out
