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
    file_picker: ft.FilePicker = field(init=False)

    def __post_init__(self) -> None:
        self.file_picker = ft.FilePicker()
        self.page.services.append(self.file_picker)

    def snack(self, msg: str) -> None:
        self.page.show_dialog(ft.SnackBar(ft.Text(msg), duration=3500))

    async def export_book(self, b: Book) -> None:
        """Export-Dialog: Ziel wählen (Default aus der Konfig), Kopie schreiben."""
        target = await self.file_picker.save_file(
            dialog_title="EPUB exportieren nach …",
            file_name=b.suggested_filename(),
            initial_directory=str(self.cfg.export_dir),
            allowed_extensions=["epub"],
            src_bytes=b.path.read_bytes(),
        )
        if target:
            log.info("Exportiert: %s -> %s", b.path.name, target)
            self.snack(f"Exportiert: {target}")
