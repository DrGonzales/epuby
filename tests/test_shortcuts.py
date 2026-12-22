"""Tests für Tastenkürzel-Matching, Keymaps und Dialog-Kontextschutz (Todo 28)."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import flet as ft

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from epuby.ui import shortcuts  # noqa: E402


def event(key, ctrl=False, shift=False, alt=False, meta=False):
    return SimpleNamespace(key=key, ctrl=ctrl, shift=shift, alt=alt, meta=meta)


class ShortcutMatchingTest(unittest.TestCase):
    def test_normalize_key_aliases(self):
        cases = {
            "Esc": "escape",
            "escape": "escape",
            "ArrowLeft": "arrowleft",
            "Left": "arrowleft",
            "Links": "arrowleft",
            "ArrowRight": "arrowright",
            "Rechts": "arrowright",
            "ArrowUp": "arrowup",
            "Hoch": "arrowup",
            "ArrowDown": "arrowdown",
            "Runter": "arrowdown",
            "+": "plus",
            "=": "plus",
            "Plus": "plus",
            "NumpadAdd": "plus",
            "-": "minus",
            "NumpadSubtract": "minus",
            "Entf": "delete",
            "Del": "delete",
            "Backspace": "backspace",
            "Return": "enter",
            " A ": "a",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(shortcuts.normalize_key(raw), expected)

    def test_parse_combo_accepts_german_and_english_names(self):
        self.assertEqual(shortcuts.parse_combo("Strg+Shift+A"), (frozenset({"ctrl", "shift"}), "a"))
        self.assertEqual(shortcuts.parse_combo("Ctrl+Shift+A"), (frozenset({"ctrl", "shift"}), "a"))
        self.assertEqual(shortcuts.parse_combo("Alt+Links"), (frozenset({"alt"}), "arrowleft"))
        self.assertEqual(shortcuts.parse_combo("Entf"), (frozenset(), "delete"))
        with self.assertRaises(ValueError):
            shortcuts.parse_combo("Strg")

    def test_event_combo_is_canonical(self):
        self.assertEqual(
            shortcuts.event_combo(event("A", ctrl=True, shift=True)),
            "Ctrl+Shift+A",
        )
        self.assertEqual(shortcuts.event_combo(event("ArrowLeft", alt=True)), "Alt+Left")
        self.assertEqual(shortcuts.event_combo(event("+", ctrl=True)), "Ctrl+Plus")

    def test_matches_requires_exact_modifiers(self):
        self.assertTrue(shortcuts.matches(event("a", ctrl=True), "Strg+A"))
        self.assertFalse(shortcuts.matches(event("A", ctrl=True, shift=True), "Strg+A"))
        self.assertTrue(shortcuts.matches(event("A", ctrl=True, shift=True), "Strg+Shift+A"))
        self.assertFalse(shortcuts.matches(event("a", ctrl=True), "Strg+Shift+A"))
        self.assertTrue(shortcuts.matches(event("ArrowLeft", alt=True), "Alt+Links"))
        self.assertFalse(shortcuts.matches(event("ArrowLeft", ctrl=True), "Alt+Links"))
        self.assertTrue(shortcuts.matches(event("1", ctrl=True), "Strg+1"))
        self.assertTrue(shortcuts.matches(event("F1"), "F1"))
        self.assertFalse(shortcuts.matches(event("F1", ctrl=True), "F1"))

    def test_plus_and_minus_tolerate_shift_and_layout_keys(self):
        for ev in (
            event("+", ctrl=True),
            event("+", ctrl=True, shift=True),
            event("=", ctrl=True),
            event("=", ctrl=True, shift=True),
        ):
            with self.subTest(ev=ev):
                self.assertTrue(shortcuts.matches(ev, "Strg+Plus"))
        self.assertTrue(shortcuts.matches(event("-", ctrl=True), "Strg+Minus"))
        self.assertTrue(shortcuts.matches(event("_", ctrl=True, shift=True), "Strg+Minus"))
        self.assertFalse(shortcuts.matches(event("+", ctrl=True, alt=True), "Strg+Plus"))

    def test_missing_event_flags_default_to_false(self):
        self.assertTrue(shortcuts.matches(SimpleNamespace(key="Escape"), "Esc"))

    def test_reader_page_turn_keys_match_german_and_flet_names(self):
        for key, combo in (
            ("PageUp", "Bild auf"),
            ("PageDown", "Bild ab"),
            (" ", "Leertaste"),
            ("Space", "Leertaste"),
            ("ArrowUp", "Pfeil hoch"),
            ("ArrowDown", "Pfeil runter"),
        ):
            with self.subTest(key=key, combo=combo):
                self.assertTrue(shortcuts.matches(event(key), combo))
                self.assertFalse(shortcuts.matches(event(key, ctrl=True), combo))
        self.assertEqual(shortcuts.normalize_key("Bild auf"), "pageup")
        self.assertEqual(shortcuts.normalize_key("Bild ab"), "pagedown")
        self.assertEqual(shortcuts.normalize_key("Leertaste"), "space")
        self.assertEqual(shortcuts.event_combo(event(" ")), "Space")

    def test_keymaps_are_complete_and_parseable(self):
        for name, keymap in (
            ("library", shortcuts.LIBRARY_SHORTCUTS),
            ("detail", shortcuts.DETAIL_SHORTCUTS),
            ("reader", shortcuts.READER_SHORTCUTS),
            ("dialogs", shortcuts.DIALOG_SHORTCUTS),
        ):
            with self.subTest(keymap=name):
                self.assertTrue(keymap)
                combos = [key for entry in keymap for key in entry.keys]
                self.assertEqual(len(combos), len(set(combos)))
                for combo in combos:
                    shortcuts.parse_combo(combo)
                for entry in keymap:
                    self.assertTrue(entry.description.strip())
                    self.assertTrue(entry.combo)

        self.assertIn("Strg+S", shortcuts.DETAIL_SHORTCUTS[0].keys)
        reader_combos = {key for entry in shortcuts.READER_SHORTCUTS for key in entry.keys}
        for key in ("Bild auf", "Bild ab", "Leertaste", "Pfeil hoch", "Pfeil runter"):
            self.assertIn(key, reader_combos)
        self.assertIn("Alt+Links", reader_combos)
        self.assertIn("Alt+Rechts", reader_combos)
        self.assertIn("F11", reader_combos)
        self.assertIn("Strg+1", reader_combos)
        self.assertIn("Alt+Hoch", reader_combos)
        library_combos = {key for entry in shortcuts.LIBRARY_SHORTCUTS for key in entry.keys}
        self.assertIn("Strg+F", library_combos)
        self.assertIn("Strg+A", library_combos)
        self.assertIn("Esc", library_combos)
        self.assertNotIn("Strg+Shift+A", library_combos)
        self.assertNotIn("Strg+Shift+L", library_combos)
        self.assertIn("F1", library_combos)
        self.assertEqual(
            [key for entry in shortcuts.DIALOG_SHORTCUTS for key in entry.keys],
            ["Esc"],
        )


class DialogGuardTest(unittest.TestCase):
    def test_alert_dialog_blocks_and_snackbar_does_not(self):
        page = SimpleNamespace(
            _dialogs=SimpleNamespace(
                controls=[
                    ft.AlertDialog(title=ft.Text("Sicherung")),
                    ft.SnackBar(ft.Text("Hinweis")),
                ]
            )
        )
        for control in page._dialogs.controls:
            control.open = True
        self.assertIsInstance(shortcuts.active_dialog(page), ft.AlertDialog)
        self.assertTrue(shortcuts.is_dialog_open(page))

        page._dialogs.controls = [ft.SnackBar(ft.Text("Hinweis"))]
        page._dialogs.controls[0].open = True
        self.assertIsNone(shortcuts.active_dialog(page))
        self.assertFalse(shortcuts.is_dialog_open(page))

    def test_topmost_open_alert_dialog_wins(self):
        first = ft.AlertDialog(title=ft.Text("Detail"))
        second = ft.AlertDialog(title=ft.Text("Löschen?"))
        first.open = True
        second.open = True
        page = SimpleNamespace(_dialogs=SimpleNamespace(controls=[first, second]))
        self.assertIs(shortcuts.active_dialog(page), second)

        second.open = False
        self.assertIs(shortcuts.active_dialog(page), first)

    def test_stub_page_dialogs_fallback(self):
        snack = ft.SnackBar(ft.Text("Hinweis"))
        alert = ft.AlertDialog(title=ft.Text("Dialog"))
        page = SimpleNamespace(dialogs=[snack])
        self.assertIsNone(shortcuts.active_dialog(page))
        page.dialogs.append(alert)
        self.assertIs(shortcuts.active_dialog(page), alert)

    def _stub_page(self, *dialogs):
        class StubPage:
            def __init__(self):
                self.dialogs = list(dialogs)
                self.pops = 0

            def pop_dialog(self):
                self.pops += 1
                if self.dialogs:
                    self.dialogs.pop()

        return StubPage()

    def test_handle_dialog_escape_closes_topmost_only(self):
        detail = ft.AlertDialog(title=ft.Text("Detail"))
        confirm = ft.AlertDialog(title=ft.Text("Löschen?"))
        page = self._stub_page(detail, confirm)
        self.assertTrue(shortcuts.handle_dialog_escape(page, event("Escape")))
        self.assertEqual(page.dialogs, [detail])
        self.assertEqual(page.pops, 1)
        self.assertTrue(shortcuts.handle_dialog_escape(page, event("Escape")))
        self.assertEqual(page.dialogs, [])
        self.assertEqual(page.pops, 2)

    def test_handle_dialog_escape_uses_custom_callback(self):
        calls = []
        dialog = ft.AlertDialog(title=ft.Text("Detail"), data={"esc": lambda: calls.append(True)})
        page = self._stub_page(dialog)
        self.assertTrue(shortcuts.handle_dialog_escape(page, event("Escape")))
        self.assertEqual(calls, [True])
        self.assertEqual(page.pops, 0)
        self.assertEqual(page.dialogs, [dialog])

    def test_handle_dialog_escape_respects_disabled_marker(self):
        dialog = ft.AlertDialog(title=ft.Text("Import"), data={"esc": False})
        page = self._stub_page(dialog)
        self.assertTrue(shortcuts.handle_dialog_escape(page, event("Escape")))
        self.assertEqual(page.pops, 0)
        self.assertEqual(page.dialogs, [dialog])

    def test_handle_dialog_escape_ignores_snackbar_and_other_keys(self):
        page = self._stub_page(ft.SnackBar(ft.Text("Hinweis")))
        self.assertFalse(shortcuts.handle_dialog_escape(page, event("Escape")))
        self.assertEqual(page.pops, 0)

        dialog = ft.AlertDialog(title=ft.Text("Dialog"))
        page = self._stub_page(dialog)
        self.assertFalse(shortcuts.handle_dialog_escape(page, event("a", ctrl=True)))
        self.assertEqual(page.dialogs, [dialog])


if __name__ == "__main__":
    unittest.main()
