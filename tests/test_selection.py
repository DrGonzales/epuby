"""Tests für die framework-freie Auswahl-, Anker- und Doppelklicklogik."""

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from epuby.ui.selection import (  # noqa: E402
    DOUBLE_CLICK_SECONDS,
    DoubleClickTracker,
    ModifierState,
    SelectionState,
    resolve_primary,
)


class ModifierStateTest(unittest.TestCase):
    def test_key_down_up_and_reset(self):
        modifiers = ModifierState()
        modifiers.key_down("Control")
        modifiers.key_down("ShiftLeft")
        self.assertTrue(modifiers.ctrl)
        self.assertTrue(modifiers.shift)
        modifiers.key_up("Control")
        self.assertFalse(modifiers.ctrl)
        self.assertTrue(modifiers.shift)
        modifiers.key_down("Meta")
        modifiers.key_down("AltGr")
        self.assertTrue(modifiers.meta)
        self.assertTrue(modifiers.alt)
        modifiers.reset()
        self.assertFalse(modifiers.ctrl or modifiers.shift or modifiers.alt or modifiers.meta)

    def test_non_modifier_keys_do_not_change_state_and_sync_sets_flags(self):
        modifiers = ModifierState()
        modifiers.key_down("A")
        self.assertFalse(modifiers.ctrl)
        modifiers.key_down("Control")
        modifiers.key_down("A")
        self.assertTrue(modifiers.ctrl)
        modifiers.sync(ctrl=False, shift=True)
        self.assertFalse(modifiers.ctrl)
        self.assertTrue(modifiers.shift)
        modifiers.sync()
        self.assertFalse(modifiers.ctrl or modifiers.shift)


class SelectionStateTest(unittest.TestCase):
    def test_select_only_replaces_and_sets_anchor(self):
        selection = SelectionState(selected={1, 2}, anchor_id=1)
        selection.select_only(3)
        self.assertEqual(selection.selected, {3})
        self.assertEqual(selection.anchor_id, 3)

    def test_toggle_adds_and_removes_and_sets_anchor(self):
        selection = SelectionState()
        self.assertTrue(selection.toggle(2))
        self.assertEqual(selection.selected, {2})
        self.assertEqual(selection.anchor_id, 2)
        self.assertFalse(selection.toggle(2))
        self.assertEqual(selection.selected, set())
        self.assertEqual(selection.anchor_id, 2)

    def test_select_range_inclusive_and_anchor_stays(self):
        selection = SelectionState(selected={9}, anchor_id=10)
        visible = [10, 20, 30, 40]
        selection.select_range(visible, 30)
        self.assertEqual(selection.selected, {10, 20, 30})
        self.assertEqual(selection.anchor_id, 10)
        selection.select_range(visible, 10)
        self.assertEqual(selection.selected, {10})

    def test_select_range_backwards(self):
        selection = SelectionState(anchor_id=40)
        selection.select_range([10, 20, 30, 40], 20)
        self.assertEqual(selection.selected, {20, 30, 40})
        self.assertEqual(selection.anchor_id, 40)

    def test_select_range_without_visible_anchor_selects_only_clicked(self):
        selection = SelectionState(selected={10, 20}, anchor_id=10)
        selection.select_range([20, 30, 40], 40)
        self.assertEqual(selection.selected, {40})
        self.assertEqual(selection.anchor_id, 40)
        selection = SelectionState(anchor_id=None)
        selection.select_range([10, 20], 20)
        self.assertEqual(selection.selected, {20})
        self.assertEqual(selection.anchor_id, 20)

    def test_select_many_clear_and_prune(self):
        selection = SelectionState(selected={1}, anchor_id=2)
        selection.select_many([2, 3])
        self.assertEqual(selection.selected, {1, 2, 3})
        selection.prune([1, 3])
        self.assertEqual(selection.selected, {1, 3})
        self.assertIsNone(selection.anchor_id)
        selection.anchor_id = 1
        selection.clear()
        self.assertEqual(selection.selected, set())
        self.assertIsNone(selection.anchor_id)


class DoubleClickAndGestureTest(unittest.TestCase):
    def test_double_click_only_same_book_within_threshold(self):
        tracker = DoubleClickTracker()
        self.assertFalse(tracker.register(1, 10.0))
        self.assertFalse(tracker.register(2, 10.1))
        self.assertFalse(tracker.register(2, 10.1 + DOUBLE_CLICK_SECONDS + 0.01))
        self.assertFalse(tracker.register(1, 20.0))
        self.assertTrue(tracker.register(1, 20.0 + DOUBLE_CLICK_SECONDS))
        # Nach dem Doppelklick ist der Zustand zurückgesetzt.
        self.assertFalse(tracker.register(1, 20.0 + DOUBLE_CLICK_SECONDS + 0.01))

    def test_modified_click_resets_double_click_window(self):
        tracker = DoubleClickTracker()
        self.assertFalse(tracker.register(1, 1.0))
        self.assertFalse(tracker.register(1, 1.1, modified=True))
        self.assertFalse(tracker.register(1, 1.2))

    def test_resolve_primary_single_ctrl_shift_and_double(self):
        selection = SelectionState()
        modifiers = ModifierState()
        tracker = DoubleClickTracker()
        visible = [1, 2, 3, 4]

        self.assertFalse(resolve_primary(selection, 2, visible, modifiers, tracker, 0.0))
        self.assertEqual(selection.selected, {2})
        self.assertEqual(selection.anchor_id, 2)

        modifiers.key_down("Control")
        self.assertFalse(resolve_primary(selection, 4, visible, modifiers, tracker, 0.1))
        self.assertEqual(selection.selected, {2, 4})
        self.assertEqual(selection.anchor_id, 4)
        self.assertFalse(resolve_primary(selection, 2, visible, modifiers, tracker, 0.2))
        self.assertEqual(selection.selected, {4})
        self.assertEqual(selection.anchor_id, 2)
        modifiers.key_up("Control")
        modifiers.key_down("Shift")
        self.assertFalse(resolve_primary(selection, 4, visible, modifiers, tracker, 0.5))
        self.assertEqual(selection.selected, {2, 3, 4})
        self.assertEqual(selection.anchor_id, 2)
        modifiers.reset()

        self.assertFalse(resolve_primary(selection, 1, visible, modifiers, tracker, 1.0))
        self.assertEqual(selection.selected, {1})
        # Zweiter Klick im Fenster öffnet Detail, ohne die Auswahl erneut zu ändern.
        self.assertTrue(resolve_primary(selection, 1, visible, modifiers, tracker, 1.2))
        self.assertEqual(selection.selected, {1})

    def test_resolve_primary_with_modifier_never_opens_detail(self):
        selection = SelectionState(selected={1}, anchor_id=1)
        modifiers = ModifierState()
        modifiers.key_down("Shift")
        tracker = DoubleClickTracker()
        self.assertFalse(resolve_primary(selection, 3, [1, 2, 3], modifiers, tracker, 1.0))
        self.assertFalse(resolve_primary(selection, 3, [1, 2, 3], modifiers, tracker, 1.1))
        self.assertEqual(selection.selected, {1, 2, 3})


if __name__ == "__main__":
    unittest.main()
