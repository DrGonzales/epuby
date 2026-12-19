"""Tests für Fenstergrößen-Logik und App-Anbindung (Todo 36)."""

import math
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import flet as ft

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from epuby.core import window as window_state  # noqa: E402
from epuby.core.window import (  # noqa: E402
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
    MIN_HEIGHT,
    MIN_WIDTH,
    SETTING_HEIGHT,
    SETTING_WIDTH,
    clamp_size,
    is_valid_dimension,
    load_window_size,
    save_window_size,
)
from epuby.db.repository import Repository  # noqa: E402
from epuby.ui.app import apply_window_size, build_window_event_handler  # noqa: E402


class WindowStateCoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Repository(Path(self.tmp.name) / "test.db")

    def tearDown(self):
        self.repo.close()
        self.tmp.cleanup()

    def test_missing_settings_fall_back_to_default_size(self):
        self.assertEqual(load_window_size(self.repo), (DEFAULT_WIDTH, DEFAULT_HEIGHT))
        self.assertEqual((DEFAULT_WIDTH, DEFAULT_HEIGHT), (1280, 860))

    def test_invalid_values_fall_back_to_default_size(self):
        for raw in ("", "   ", "abc", "0", "-5", "nan", "inf", "-inf"):
            with self.subTest(raw=raw):
                self.repo.set_setting(SETTING_WIDTH, raw)
                self.repo.set_setting(SETTING_HEIGHT, raw)
                self.assertEqual(load_window_size(self.repo), (1280, 860))

    def test_one_invalid_value_uses_its_default(self):
        self.repo.set_setting(SETTING_WIDTH, "1400")
        self.repo.set_setting(SETTING_HEIGHT, "quatsch")
        self.assertEqual(load_window_size(self.repo), (1400, DEFAULT_HEIGHT))

    def test_valid_values_survive_and_clamp_to_minimum(self):
        self.repo.set_setting(SETTING_WIDTH, "500")
        self.repo.set_setting(SETTING_HEIGHT, "300")
        self.assertEqual(load_window_size(self.repo), (MIN_WIDTH, MIN_HEIGHT))
        self.assertEqual(load_window_size(self.repo), (960, 620))

        self.repo.set_setting(SETTING_WIDTH, "500")
        self.repo.set_setting(SETTING_HEIGHT, "900")
        self.assertEqual(load_window_size(self.repo), (MIN_WIDTH, 900))

    def test_save_and_load_roundtrip(self):
        self.assertTrue(save_window_size(self.repo, 1400, 900))
        self.assertEqual(self.repo.get_setting(SETTING_WIDTH), "1400")
        self.assertEqual(self.repo.get_setting(SETTING_HEIGHT), "900")
        self.assertEqual(load_window_size(self.repo), (1400, 900))

        self.assertTrue(save_window_size(self.repo, 1366.5, 768.25))
        self.assertEqual(load_window_size(self.repo), (1366.5, 768.25))

    def test_save_clamps_to_minimum(self):
        self.assertTrue(save_window_size(self.repo, 500, 300))
        self.assertEqual(load_window_size(self.repo), (MIN_WIDTH, MIN_HEIGHT))

    def test_save_rejects_invalid_values_without_overwriting(self):
        self.assertTrue(save_window_size(self.repo, 1400, 900))
        for width, height in (
            (None, 900),
            (1400, ""),
            ("abc", 900),
            (0, 900),
            (-10, 900),
            (1400, math.nan),
            (1400, math.inf),
            (True, 900),
        ):
            with self.subTest(width=width, height=height):
                self.assertFalse(save_window_size(self.repo, width, height))
                self.assertEqual(load_window_size(self.repo), (1400, 900))

    def test_helpers_validate_and_clamp(self):
        self.assertTrue(is_valid_dimension("12"))
        self.assertTrue(is_valid_dimension(960.5))
        self.assertFalse(is_valid_dimension(False))
        self.assertFalse(is_valid_dimension("nan"))
        self.assertEqual(clamp_size(100, 100), (960, 620))
        self.assertEqual(window_state.DEFAULT_WIDTH, 1280)


class WindowAppBindingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Repository(Path(self.tmp.name) / "test.db")
        self.window = SimpleNamespace(
            width=None,
            height=None,
            min_width=None,
            min_height=None,
            full_screen=False,
            minimized=False,
            maximized=False,
            prevent_close=False,
            on_event=None,
        )

    def tearDown(self):
        self.repo.close()
        self.tmp.cleanup()

    def test_apply_window_size_uses_saved_size_and_minimum(self):
        save_window_size(self.repo, 1400, 900)
        apply_window_size(self.window, self.repo)
        self.assertEqual(self.window.width, 1400)
        self.assertEqual(self.window.height, 900)
        self.assertEqual(self.window.min_width, MIN_WIDTH)
        self.assertEqual(self.window.min_height, MIN_HEIGHT)

    def test_apply_window_size_uses_defaults_on_load_error(self):
        repo = SimpleNamespace(get_setting=mock.Mock(side_effect=RuntimeError("db kaputt")))
        with self.assertLogs("epuby.ui.app", level="ERROR"):
            apply_window_size(self.window, repo)
        self.assertEqual(self.window.width, DEFAULT_WIDTH)
        self.assertEqual(self.window.height, DEFAULT_HEIGHT)
        self.assertEqual(self.window.min_width, MIN_WIDTH)
        self.assertEqual(self.window.min_height, MIN_HEIGHT)

    def test_resized_and_close_save_size(self):
        save_window_size(self.repo, 1200, 800)
        self.window.width, self.window.height = 1400, 900
        handler = build_window_event_handler(self.window, lambda: self.repo)

        handler(SimpleNamespace(type=ft.WindowEventType.RESIZE))
        self.assertEqual(load_window_size(self.repo), (1200, 800))

        handler(SimpleNamespace(type=ft.WindowEventType.RESIZED))
        self.assertEqual(load_window_size(self.repo), (1400, 900))

        self.window.width, self.window.height = 1500, 950
        handler(SimpleNamespace(type=ft.WindowEventType.CLOSE))
        self.assertEqual(load_window_size(self.repo), (1500, 950))
        self.assertFalse(self.window.prevent_close)

    def test_fullscreen_minimized_and_maximized_are_not_saved(self):
        save_window_size(self.repo, 1200, 800)
        for flag in ("full_screen", "minimized", "maximized"):
            with self.subTest(flag=flag):
                save_window_size(self.repo, 1200, 800)
                self.window.width, self.window.height = 1400, 900
                setattr(self.window, flag, True)
                handler = build_window_event_handler(self.window, lambda: self.repo)
                handler(SimpleNamespace(type=ft.WindowEventType.RESIZED))
                handler(SimpleNamespace(type=ft.WindowEventType.CLOSE))
                self.assertEqual(load_window_size(self.repo), (1200, 800))
                self.assertFalse(self.window.prevent_close)
                setattr(self.window, flag, False)

    def test_zen_fullscreen_does_not_overwrite_size(self):
        save_window_size(self.repo, 1200, 800)
        self.window.width, self.window.height = 1920, 1080
        self.window.full_screen = True
        handler = build_window_event_handler(self.window, lambda: self.repo)
        handler(SimpleNamespace(type=ft.WindowEventType.RESIZED))
        handler(SimpleNamespace(type=ft.WindowEventType.CLOSE))
        self.assertEqual(load_window_size(self.repo), (1200, 800))

    def test_invalid_window_dimensions_are_not_saved(self):
        save_window_size(self.repo, 1200, 800)
        handler = build_window_event_handler(self.window, lambda: self.repo)
        for width, height in ((None, 900), (1400, 0), (math.nan, 900), ("x", 900)):
            with self.subTest(width=width, height=height):
                self.window.width, self.window.height = width, height
                handler(SimpleNamespace(type=ft.WindowEventType.RESIZED))
                self.assertEqual(load_window_size(self.repo), (1200, 800))

    def test_save_error_is_logged_and_does_not_raise(self):
        self.window.width, self.window.height = 1400, 900
        repo = SimpleNamespace(set_setting=mock.Mock(side_effect=RuntimeError("voll")))
        handler = build_window_event_handler(self.window, lambda: repo)
        with self.assertLogs("epuby.ui.app", level="ERROR"):
            handler(SimpleNamespace(type=ft.WindowEventType.RESIZED))
        self.assertFalse(self.window.prevent_close)


if __name__ == "__main__":
    unittest.main()
