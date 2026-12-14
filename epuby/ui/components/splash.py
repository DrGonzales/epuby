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

# Knackige, zur Jahreszeit passende Splash-Zeile.
SLOGANS = {
    "fruehjahr": "Frische Seiten, frischer Kopf.",
    "sommer": "Sommer, Sonne, schmökern.",
    "herbst": "Einkuscheln und abtauchen.",
    "winter": "Draußen kalt, drinnen Geschichten.",
}


def season_for_month(month: int) -> str:
    """Meteorologische Jahreszeit zu einem Monat (1–12)."""
    for name, months in SEASONS.items():
        if month in months:
            return name
    return "winter"


def _copy_asset(src: Path, target: Path) -> bool:
    """Kopiert eine Ressource in den Asset-Ordner (nur bei neuerer Quelle)."""
    if not src.is_file():
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists() or target.stat().st_mtime < src.stat().st_mtime:
        shutil.copy2(src, target)
    return target.exists()


def set_app_icon(page: ft.Page, assets_dir: Path) -> None:
    """Setzt das Sommer-Bild als Fenster-Icon (Asset ``app/icon.png``)."""
    src = PROJECT_ROOT / "resources" / "icon.png"
    rel = "app/icon.png"
    if not _copy_asset(src, assets_dir / rel):
        return
    window = getattr(page, "window", None)
    if window is not None:
        window.icon = rel


def show_splash(page: ft.Page, assets_dir: Path, duration: float = 2.0) -> None:
    """Zeigt den Splash als Overlay; blendet nach `duration` Sekunden oder Klick aus.

    Das große Jahreszeiten-Bild wird in den Asset-Ordner kopiert
    (splash/<name>.png), damit es über den Flet-Asset-Server ausgeliefert wird.
    """
    name = season_for_month(date.today().month)
    rel = f"splash/{name}.png"
    has_image = _copy_asset(PROJECT_ROOT / "resources" / f"{name}.png", assets_dir / rel)

    window = getattr(page, "window", None)
    win_w = getattr(window, "width", None) or 1280
    win_h = getattr(window, "height", None) or 860
    size = max(360, min(680, int(min(win_w, win_h) * 0.68)))

    visual: ft.Control = (
        ft.Container(
            width=size,
            height=size,
            border_radius=24,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            content=ft.Image(src=rel, fit=ft.BoxFit.COVER, expand=True, cache_width=1024),
        )
        if has_image
        else ft.Icon(ft.Icons.AUTO_STORIES, size=size // 3, color=SEED)
    )
    splash = ft.Container(
        expand=True,
        bgcolor=ft.Colors.SURFACE,
        alignment=ft.Alignment.CENTER,
        content=ft.Column(
            [
                visual,
                ft.Text(
                    SLOGANS[name],
                    size=30,
                    weight=ft.FontWeight.BOLD,
                    color=SEED,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Text("epuby", size=14, color=ft.Colors.ON_SURFACE_VARIANT),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=18,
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
