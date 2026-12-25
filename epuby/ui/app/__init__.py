"""epuby-App als Paket aus Anwendung, Fenster, Tastatur, Backup und CLI."""

from __future__ import annotations

from epuby.ui.app.application import EpubyApplication, main
from epuby.ui.app.cli import _parse_args as _parse_args
from epuby.ui.app.cli import _print_backup as _print_backup
from epuby.ui.app.cli import run
from epuby.ui.app.formatting import format_backup_time, format_size
from epuby.ui.app.keyboard import build_library_keyboard_handler
from epuby.ui.app.window import apply_window_size, build_window_event_handler

_format_size = format_size
_format_backup_time = format_backup_time

__all__ = [
    "EpubyApplication",
    "apply_window_size",
    "build_library_keyboard_handler",
    "build_window_event_handler",
    "main",
    "run",
]
