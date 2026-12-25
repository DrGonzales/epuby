"""Kapitel-, Seiten- und Scroll-Navigation der Leseansicht."""

from __future__ import annotations

import asyncio
import logging

import flet as ft

from epuby.ui import pagination
from epuby.ui.views.reader import common
from epuby.ui.views.reader.constants import PAGE_SCROLL_DURATION

log = logging.getLogger(__name__)


class ReaderReadingMixin:
    """Vermessung, Seitenwechsel, Kapitelwahl und Positionsspeicherung."""

    def _on_content_size(self, e) -> None:
        """Übernimmt die tatsächlich gerenderte Inhaltshöhe des Kapitels."""
        height = float(getattr(e, "height", 0) or 0)
        if height <= 0:
            return
        changed = abs(height - self.content_height) > 0.5
        if not changed and not self._loading_chapter:
            return
        self.content_height = height
        self._loading_chapter = False
        self._load_token += 1
        self._apply_layout()

    def _on_viewport_size(self, e) -> None:
        """Übernimmt die sichtbare Höhe der Scrollfläche (inkl. Fenster-Resize)."""
        height = float(getattr(e, "height", 0) or 0)
        if height <= 0 or abs(height - self.viewport) <= 0.5:
            return
        self.viewport = height
        self._invalidate_other_measurements()
        if not self._loading_chapter and self.content_height > 0:
            self._apply_layout()

    def _apply_layout(self) -> None:
        """Berechnet Seitenzahl, Auffüll-Spacer und Seitenposition neu."""
        if self.content_height <= 0:
            return
        pages = pagination.page_count(self.content_height, self.viewport)
        total = pages * self.viewport
        spacer = max(0.0, total - self.content_height)
        old_spacer = float(self.bottom_spacer.height or 0)
        spacer_changed = abs(spacer - old_spacer) > 0.5
        if spacer_changed:
            self.bottom_spacer.height = spacer
            common._update(self.bottom_spacer)
        self.extent = total
        idx = self.state["idx"]
        self.page_counts[idx] = pages
        self.measured[idx] = True
        self.state["pages"] = pages
        pending_last = self._pending_last_page
        if pending_last:
            self._pending_last_page = False
            self.state["page"] = max(0, pages - 1)
        else:
            self.state["page"] = pagination.clamp_page(self.state["page"], pages)
        self._sync_page_controls()
        self._scroll_to_page(
            self.state["page"],
            delay=0.05 if spacer_changed else 0.0,
        )
        if pending_last:
            self._save_position()

    def _on_scroll(self, e) -> None:
        """Schnappt nach Benutzer-Scrollen auf die nächste Seitenkante."""
        if self.state["closed"] or self._loading_chapter or self._syncing:
            return
        if getattr(e, "event_type", None) != ft.ScrollType.END:
            return
        if not self.measured[self.state["idx"]]:
            return
        pixels = max(0.0, float(getattr(e, "pixels", 0) or 0))
        extent = self.extent if self.extent > 0 else None
        expected = pagination.page_offset(self.state["page"], self.viewport, extent)
        if abs(pixels - expected) <= 2.0:
            return
        page = pagination.clamp_page(
            pagination.page_from_offset(pixels, self.viewport, extent),
            self.state["pages"],
        )
        if page == self.state["page"]:
            self._scroll_to_page(page)
            return
        self.state["page"] = page
        self._sync_page_controls()
        self._scroll_to_page(page)
        self._save_position()

    def _sync_page_controls(self) -> None:
        counts = self.page_counts
        self.page_label.value = pagination.page_label(self.state["page"], self.state["pages"])
        self.page_prev_btn.disabled = (
            pagination.prev_position(self.state["idx"], self.state["page"], counts) is None
        )
        self.page_next_btn.disabled = (
            pagination.next_position(self.state["idx"], self.state["page"], counts) is None
        )
        for control in (self.page_label, self.page_prev_btn, self.page_next_btn):
            common._update(control)

    def _turn(self, delta: int) -> None:
        """Blättert eine Seite, auch über Kapitelgrenzen (an Buchgrenzen kein Op)."""
        if self.state["closed"] or not self.chapters or self._loading_chapter:
            return
        idx = self.state["idx"]
        if delta < 0 and self.state["page"] == 0 and idx > 0 and not self.measured[idx - 1]:
            # Vorheriges Kapitel wurde noch nicht gemessen: dort auf der letzten
            # Seite landen, sobald seine tatsächliche Seitenzahl feststeht.
            self._go(idx - 1, page=0, save=True, to_last=True)
            return
        position = (pagination.next_position if delta > 0 else pagination.prev_position)(
            idx, self.state["page"], self.page_counts
        )
        if position is None:
            return
        self._go(position[0], page=position[1], save=True)

    def _on_link(self, e) -> None:
        href = getattr(e, "data", "") or ""
        if href.startswith(("http://", "https://")):
            return
        idx = self.reader.find_chapter(href, relative_to=self.chapters[self.state["idx"]].href)
        if idx is not None:
            self._go(idx, save=True)

    def _go(
        self,
        idx: int,
        page: int = 0,
        save: bool = False,
        initial: bool = False,
        duration: int = PAGE_SCROLL_DURATION,
        to_last: bool = False,
    ) -> None:
        if not self.chapters:
            return
        idx = max(0, min(len(self.chapters) - 1, idx))
        content_changed = idx != self.state["idx"] or initial
        if content_changed:
            self.extent = 0.0
            self.measured[idx] = False
            self._pending_last_page = bool(to_last)
            self._loading_chapter = True
            self.bottom_spacer.height = 0
        self.state["idx"] = idx
        self.state["pages"] = max(1, self.page_counts[idx])
        self.state["page"] = max(0, int(page))
        controls = []
        if content_changed:
            self.md.value = self.reader.chapter_markdown(idx)
            controls.extend((self.md, self.bottom_spacer))
        self.chapter_dd.value = str(idx)
        self.prev_btn.disabled = idx == 0
        self.next_btn.disabled = idx == len(self.chapters) - 1
        controls.extend((self.chapter_dd, self.prev_btn, self.next_btn))
        self._sync_page_controls()
        for control in controls:
            common._update(control)
        if save and not self._pending_last_page:
            self._save_position()
        if content_changed:
            # Alten Scroll-Offset sofort zurücksetzen, bevor der neue Inhalt
            # sichtbar wird (sonst klemmt Flutter ihn an die neue Inhaltshöhe).
            self._scroll_to_offset(0, duration=0)
            self._schedule_layout_fallback(idx)
        elif self.measured[idx]:
            self._scroll_to_page(self.state["page"], duration=duration)

    def _schedule_layout_fallback(self, idx: int) -> None:
        """Falls ein Kapitel exakt so hoch ist wie das vorige, kommt kein
        Größenereignis; dann nach kurzer Frist mit der bekannten Höhe rechnen."""
        self._load_token += 1
        token = self._load_token
        if not hasattr(self.page, "run_task"):
            return

        async def fallback() -> None:
            await asyncio.sleep(0.15)
            if token != self._load_token or self.state["closed"]:
                return
            if self.state["idx"] != idx or not self._loading_chapter:
                return
            if self.content_height <= 0:
                # Noch nie vermessen: auf das Größenereignis warten.
                return
            self._loading_chapter = False
            self._apply_layout()

        self.page.run_task(fallback)

    def _scroll_to_page(self, page: int, duration: int = 0, delay: float = 0.0) -> None:
        extent = self.extent if self.extent > 0 else None
        offset = pagination.page_offset(page, self.viewport, extent)
        self._scroll_to_offset(offset, duration=duration, delay=delay)

    def _scroll_to_offset(self, offset: float, duration: int = 0, delay: float = 0.0) -> None:
        if not hasattr(self.page, "run_task"):
            return
        self._scroll_generation += 1
        generation = self._scroll_generation
        self._syncing = True

        async def scroller() -> None:
            if generation != self._scroll_generation or self.state["closed"]:
                return
            try:
                if delay > 0:
                    await asyncio.sleep(delay)
                if generation != self._scroll_generation or self.state["closed"]:
                    return
                await self.scroll_col.scroll_to(offset=offset, duration=duration)
                await asyncio.sleep(duration / 1000.0 + 0.1)
            except Exception:
                log.debug("Scrollen im Reader fehlgeschlagen", exc_info=True)
            finally:
                if generation == self._scroll_generation:
                    self._syncing = False

        self.page.run_task(scroller)

    def _save_position(self) -> None:
        self.ctx.lib.repo.save_reading_position(self.book.id, self.state["idx"], self.state["page"])

    def close(self) -> None:
        """Speichert die Position und gibt die Bibliothek zurück."""
        if self.state["closed"]:
            return
        self.state["closed"] = True
        if self.state["zen"]:
            self._exit_zen()
        self.page.on_keyboard_event = self._prev_keyboard
        self._save_position()
        self.on_close()
