"""App-Kontext: Page, Library, Konfig und gemeinsame Aktionen (Snack, Export)."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

import flet as ft

from epuby.core.config import Config
from epuby.core.library import Book, Library

log = logging.getLogger(__name__)


@dataclass
class AppContext:
    page: ft.Page
    lib: Library
    cfg: Config
    busy: bool = False
    busy_label: str = ""
    file_picker: ft.FilePicker = field(init=False)

    def __post_init__(self) -> None:
        self.file_picker = ft.FilePicker()
        self.page.services.append(self.file_picker)

    def begin_operation(self, label: str = "") -> bool:
        """Reserviert das Betriebs-Flag für eine Datenoperation."""
        if self.busy:
            return False
        self.busy = True
        self.busy_label = label
        return True

    def end_operation(self) -> None:
        """Gibt das Betriebs-Flag frei (auch im Fehlerfall aufzurufen)."""
        self.busy = False
        self.busy_label = ""

    def snack(self, msg: str) -> None:
        self.page.show_dialog(ft.SnackBar(ft.Text(msg), duration=3500))

    async def export_book(self, b: Book) -> str | None:
        """Export-Dialog: Ziel wählen (Default aus der Konfig), Kopie schreiben.

        Liefert den Zielpfad oder ``None`` bei Abbruch/Fehler. Nach erfolgreichem
        Schreiben wird der Export-Zeitstempel in der DB gesetzt.
        """
        try:
            target = await self.file_picker.save_file(
                dialog_title="EPUB exportieren nach …",
                file_name=b.suggested_filename(),
                initial_directory=str(self.cfg.export_dir),
                allowed_extensions=["epub"],
                src_bytes=b.path.read_bytes(),
            )
        except OSError as exc:
            log.error("Export fehlgeschlagen: %s: %s", b.path.name, exc)
            self.snack(f"Export fehlgeschlagen: {exc}")
            return None
        if not target:
            return None
        self.lib.repo.mark_exported([b.id])
        fresh = self.lib.get(b.id)
        if fresh is not None:
            b.last_exported = fresh.last_exported
        log.info("Exportiert: %s -> %s", b.path.name, target)
        self.snack(f"Exportiert: {target}")
        return target
