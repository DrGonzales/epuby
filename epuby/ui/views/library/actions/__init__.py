"""Aktionen der Bibliothek als Mixin-Paket aus Export, Verwaltung, Bearbeitung und Löschen."""

from __future__ import annotations

from epuby.ui.views.library import common
from epuby.ui.views.library.actions.delete import LibraryDeleteMixin
from epuby.ui.views.library.actions.edit import LibraryEditMixin
from epuby.ui.views.library.actions.export import LibraryExportMixin
from epuby.ui.views.library.actions.manage import LibraryManageMixin


class LibraryActionsMixin(
    LibraryExportMixin,
    LibraryManageMixin,
    LibraryEditMixin,
    LibraryDeleteMixin,
):
    """Bündelt die Aktionsgruppen der Bibliotheksansicht."""

    def _set_status(self, text: str) -> None:
        self.status.value = text
        common._update(self.status)
