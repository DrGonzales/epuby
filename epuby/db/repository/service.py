"""SQLite-Repository als Komposition fachlicher Mixins."""

from __future__ import annotations

from epuby.db.repository.base import RepositoryBase
from epuby.db.repository.books import BooksMixin
from epuby.db.repository.collections import CollectionsMixin
from epuby.db.repository.search import SearchMixin
from epuby.db.repository.settings import SettingsMixin


class Repository(BooksMixin, CollectionsMixin, SearchMixin, SettingsMixin, RepositoryBase):
    """Fassade für Bücher, Sammlungen, Suche, Einstellungen und Lesepositionen."""
