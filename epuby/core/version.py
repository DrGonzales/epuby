"""App-Version aus den installierten Metadaten (Fallback für den Quellstart)."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

FALLBACK_VERSION = "0.1.0"


def app_version() -> str:
    try:
        return version("epuby")
    except PackageNotFoundError:
        return FALLBACK_VERSION
