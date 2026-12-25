"""Zen-Modus, Tastenkürzel-Dialog und Tastatursteuerung des Readers."""

from __future__ import annotations

from epuby.ui.components.shortcuts import build_shortcuts_dialog
from epuby.ui.shortcuts import handle_dialog_escape, is_dialog_open, matches
from epuby.ui.views.reader.constants import WIDTH_STEP


class ReaderZenMixin:
    """Vollbild-Zen-Modus und Tastaturkürzel der Leseansicht."""

    def _enter_zen(self) -> None:
        """Blendet die Leisten aus und wechselt nach Möglichkeit ins Vollbild."""
        if self.state["zen"] or self.state["closed"]:
            return
        self.state["zen"] = True
        window = getattr(self.page, "window", None)
        if window is not None:
            self._fullscreen_before = bool(getattr(window, "full_screen", False))
            window.full_screen = True
        self.page.appbar = None
        self.toolbar.visible = False
        self.divider.visible = False
        self.zen_exit.visible = True
        self.ctx.snack("Zen-Modus: Esc oder die Schaltfläche oben rechts beendet ihn.")
        self._refresh()

    def _exit_zen(self) -> None:
        """Stellt Leisten und den vorherigen Vollbildzustand wieder her."""
        if not self.state["zen"]:
            return
        self.state["zen"] = False
        window = getattr(self.page, "window", None)
        if window is not None:
            window.full_screen = self._fullscreen_before
        self.page.appbar = self.appbar
        self.toolbar.visible = True
        self.divider.visible = True
        self.zen_exit.visible = False
        self._refresh()

    def _toggle_zen(self) -> None:
        if self.state["zen"]:
            self._exit_zen()
        else:
            self._enter_zen()

    def _show_shortcuts(self, e=None) -> None:
        """Öffnet den Tastenkürzel-Dialog (AppBar-Button oder F1)."""
        if self.state["closed"] or is_dialog_open(self.page):
            return
        self.page.show_dialog(build_shortcuts_dialog(self.page))

    def _on_keyboard(self, e) -> None:
        if handle_dialog_escape(self.page, e):
            return
        if is_dialog_open(self.page):
            return
        if matches(e, "F1"):
            self._show_shortcuts()
        elif matches(e, "F11"):
            self._toggle_zen()
        elif matches(e, "Esc"):
            if self.state["zen"]:
                self._exit_zen()
        elif matches(e, "Alt+Links"):
            self._go(self.state["idx"] - 1, save=True)
        elif matches(e, "Alt+Rechts"):
            self._go(self.state["idx"] + 1, save=True)
        elif matches(e, "Bild auf") or matches(e, "Pfeil hoch"):
            self._turn(-1)
        elif matches(e, "Bild ab") or matches(e, "Leertaste") or matches(e, "Pfeil runter"):
            self._turn(1)
        elif matches(e, "Strg+Plus"):
            self._change_font(2)
        elif matches(e, "Strg+Minus"):
            self._change_font(-2)
        elif matches(e, "Strg+Links"):
            self._change_width_by(-WIDTH_STEP)
        elif matches(e, "Strg+Rechts"):
            self._change_width_by(WIDTH_STEP)
        elif matches(e, "Strg+1"):
            self._set_scheme("hell")
        elif matches(e, "Strg+2"):
            self._set_scheme("sepia")
        elif matches(e, "Strg+3"):
            self._set_scheme("dunkel")
        elif matches(e, "Alt+Hoch"):
            self._nudge_temperature(0.1)
        elif matches(e, "Alt+Runter"):
            self._nudge_temperature(-0.1)
