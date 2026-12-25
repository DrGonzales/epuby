"""Import-Ablauf und Ergebnisdialog der Bibliotheksansicht."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from pathlib import Path

import flet as ft

from epuby.core.library import import_csv
from epuby.ui.views.library import common

log = logging.getLogger(__name__)


class LibraryImportMixin:
    """Ordnerauswahl, Worker-Import mit Fortschritt und CSV-Protokoll."""

    @staticmethod
    def _import_start_dir() -> str:
        """Startordner: ``~/epuby/import``, falls vorhanden, sonst Home."""
        candidate = Path.home() / "epuby" / "import"
        return str(candidate if candidate.is_dir() else Path.home())

    async def _import_clicked(self, e) -> None:
        """Import mit Betriebs-Flag; parallele Datenoperationen werden abgelehnt."""
        self.reset_modifiers()
        if not self.ctx.begin_operation("Import"):
            self.ctx.snack("Es läuft bereits eine Datenoperation – bitte warten.")
            return
        try:
            await self._import_flow()
        finally:
            self.ctx.end_operation()

    async def _import_flow(self) -> None:
        """Ordner wählen, EPUBs mit Fortschritt im Worker kopieren, danach indizieren."""
        page = self.ctx.page
        source = await self.ctx.file_picker.get_directory_path(
            dialog_title="EPUB-Ordner wählen",
            initial_directory=self._import_start_dir(),
        )
        if not source:
            return
        source_path = Path(source)
        try:
            total = sum(
                1 for p in source_path.iterdir() if p.is_file() and p.suffix.lower() == ".epub"
            )
        except OSError as exc:
            log.error("Import fehlgeschlagen: %s", exc)
            self.ctx.snack(f"Import fehlgeschlagen: {exc}")
            return
        if total == 0:
            message = "Keine EPUB-Dateien im Ordner gefunden"
            self.ctx.snack(message)
            self._set_status(message)
            return

        self.import_btn.disabled = True
        common._update(self.import_btn)
        self._set_status(f"Importiere EPUBs aus {source} …")

        progress = ft.ProgressBar(value=0)
        progress_text = ft.Text(f"0 von {total}")
        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Importiere EPUBs …"),
                content=ft.Column([progress_text, progress], spacing=12, tight=True),
                data={"esc": False},
            )
        )
        active = True
        loop = asyncio.get_running_loop()

        def on_progress(done: int, count: int, entry: dict) -> None:
            def apply() -> None:
                if not active:
                    return
                progress.value = done / count if count else 1.0
                progress_text.value = f"{done} von {count}: {Path(entry['source']).name}"
                common._update(progress)
                common._update(progress_text)

            loop.call_soon_threadsafe(apply)

        try:
            result = await asyncio.to_thread(
                self.lib.import_books, source_path, self.lib.repo.file_hashes(), on_progress
            )
        except Exception as exc:  # Ordner nicht lesbar o. Ä.
            active = False
            page.pop_dialog()
            log.error("Import fehlgeschlagen: %s", exc)
            self.import_btn.disabled = False
            common._update(self.import_btn)
            self.refresh()
            self.ctx.snack(f"Import fehlgeschlagen: {exc}")
            return
        active = False
        page.pop_dialog()
        self.import_btn.disabled = False
        common._update(self.import_btn)

        imported = len(result["imported"])
        duplicates = len(result["duplicates"])
        failed = result["failed"]
        if imported or failed:
            self.lib.sync()
            self.total_covers = self.lib.repo.covers_count()
            self.refresh_filters()
            self.refresh()
        else:
            self.refresh()
        message = self._import_message(imported, duplicates, failed)
        self.ctx.snack(message)
        self._set_status(message)
        self._show_import_result(result)

    def _show_import_result(self, result: dict) -> None:
        """Ergebnisdialog mit Liste und speicherbarem CSV-Protokoll (Todo 24)."""
        self.reset_modifiers()
        page = self.ctx.page
        rows = []
        for entry in result.get("entries", []):
            status = entry.get("status", "")
            if status == "importiert":
                icon, color = ft.Icons.CHECK_CIRCLE, ft.Colors.GREEN
                detail = Path(entry["target"]).name if entry.get("target") else ""
            elif status == "dublette":
                icon, color = ft.Icons.CONTENT_COPY, ft.Colors.ON_SURFACE_VARIANT
                detail = entry.get("reason", "")
            else:
                icon, color = ft.Icons.ERROR, ft.Colors.ERROR
                detail = entry.get("reason", "")
            rows.append(
                ft.Row(
                    [
                        ft.Icon(icon, color=color, size=18),
                        ft.Column(
                            [
                                ft.Text(Path(entry["source"]).name, size=13),
                                ft.Text(detail, size=11, color=ft.Colors.ON_SURFACE_VARIANT),
                            ],
                            spacing=2,
                            expand=True,
                        ),
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                )
            )
        summary = self._import_message(
            len(result["imported"]), len(result["duplicates"]), result["failed"]
        )

        async def save_log(e) -> None:
            target = await self.ctx.file_picker.save_file(
                dialog_title="Import-Protokoll speichern …",
                file_name=f"import-{datetime.now():%Y%m%d-%H%M%S}.csv",
                initial_directory=str(self.ctx.cfg.export_dir),
                allowed_extensions=["csv"],
                src_bytes=import_csv(result).encode("utf-8-sig"),
            )
            if target:
                self.ctx.snack(f"Protokoll gespeichert: {target}")

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("Import abgeschlossen"),
                content=ft.Container(
                    width=720,
                    content=ft.Column(
                        [
                            ft.Text(summary, size=13, weight=ft.FontWeight.BOLD),
                            ft.Column(rows, spacing=8, scroll=ft.ScrollMode.AUTO, height=360),
                        ],
                        spacing=12,
                        tight=True,
                    ),
                ),
                actions=[
                    ft.OutlinedButton(
                        "Protokoll speichern …",
                        icon=ft.Icons.SAVE_ALT,
                        on_click=save_log,
                    ),
                    ft.FilledButton("Schließen", on_click=lambda e: page.pop_dialog()),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
        )

    @staticmethod
    def _import_message(imported: int, duplicates: int, failed: list[tuple[str, str]]) -> str:
        if not imported and not duplicates and not failed:
            return "Keine EPUB-Dateien im Ordner gefunden"
        parts = [f"{imported} importiert", f"{duplicates} Dubletten übersprungen"]
        if failed:
            failed = list(failed)
            names = ", ".join(name for name, _ in failed[:3])
            suffix = f" (+{len(failed) - 3} weitere)" if len(failed) > 3 else ""
            parts.append(f"{len(failed)} fehlgeschlagen: {names}{suffix}")
        return ", ".join(parts)
