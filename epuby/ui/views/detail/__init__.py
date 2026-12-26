"""Detail-Dialog als Paket aus Aufbereitung, Formular-Bausteinen und Ablauf."""

from __future__ import annotations

from epuby.core.authors import format_authors, parse_authors
from epuby.ui.views.detail.formatting import format_exported
from epuby.ui.views.detail.view import open_detail

__all__ = ["format_authors", "format_exported", "open_detail", "parse_authors"]
