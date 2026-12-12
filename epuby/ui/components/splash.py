"""Splashscreen: „Happy reading“ mit Jahreszeiten-Bild aus resources/ (Todo 9)."""

from __future__ import annotations

import asyncio
import shutil
from datetime import date
from pathlib import Path

import flet as ft

from epuby.core.config import PROJECT_ROOT
from epuby.ui.theme import SEED

SEASONS = {
    "fruehjahr": (3, 4, 5),
    "sommer": (6, 7, 8),
    "herbst": (9, 10, 11),
    "winter": (12, 1, 2),
}


def season_for_month(month: int) -> str:
    """Meteorologische Jahreszeit zu einem Monat (1–12)."""
    for name, months in SEASONS.items():
        if month in months:
            return name
    return "winter"


def show_splash(page: ft.Page, assets_dir: Path, duration: float = 2.0) -> None:
    """Zeigt den Splash als Overlay; blendet nach `duration` Sekunden oder Klick aus.

    Das Jahreszeiten-Bild wird in den Asset-Ordner kopiert (splash/<name>.png),
    damit es über den Flet-Asset-Server ausgeliefert werden kann.
    """
    name = season_for_month(date.today().month)
    src = PROJECT_ROOT / "resources" / f"{name}.png"
    rel = f"splash/{name}.png"
    target = assets_dir / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    if src.is_file() and (not target.exists() or target.stat().st_mtime < src.stat().st_mtime):
        shutil.copy2(src, target)

    visual: ft.Control = (
        ft.Image(src=rel, width=340, height=340, fit=ft.BoxFit.CONTAIN, border_radius=16)
        if target.exists()
        else ft.Icon(ft.Icons.AUTO_STORIES, size=96, color=SEED)
    )
    splash = ft.Container(
        expand=True,
        bgcolor=ft.Colors.SURFACE,
        alignment=ft.Alignment.CENTER,
        content=ft.Column(
            [
                visual,
                ft.Text("Happy reading", size=30, weight=ft.FontWeight.BOLD, color=SEED),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=16,
            tight=True,
        ),
    )

    def dismiss() -> None:
        if splash in page.overlay:
            page.overlay.remove(splash)
            page.update()

    splash.on_click = lambda e: dismiss()
    page.overlay.append(splash)
    page.update()

    async def auto_dismiss() -> None:
        await asyncio.sleep(duration)
        dismiss()

    page.run_task(auto_dismiss)
