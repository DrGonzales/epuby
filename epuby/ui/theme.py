"""Gemeinsame Design-Konstanten der UI."""

from dataclasses import dataclass

import flet as ft

SEED = ft.Colors.TEAL


@dataclass(frozen=True)
class ReaderPalette:
    """Farben der Leseansicht (unabhängig vom App-Theme)."""

    background: str
    text: str
    muted: str
    accent: str
    divider: str


# Grundfarben je Leseschema: (Hintergrund, Text, Sekundärtext, Akzent)
_READER_SCHEMES = {
    "hell": ("#FAF8F3", "#1C1B19", "#5C5852", "#00695C"),
    "sepia": ("#F4ECD8", "#3B3024", "#6E5C46", "#7A4E1D"),
    "dunkel": ("#191A1C", "#E9E5DC", "#A9A49A", "#7FD1C0"),
}


def _clamp_channel(value: float) -> int:
    return max(0, min(255, int(round(value))))


def _hex_to_rgb(color: str) -> tuple[int, int, int]:
    value = color.lstrip("#")
    if len(value) == 3:
        value = "".join(c * 2 for c in value)
    r, g, b = (int(value[i : i + 2], 16) for i in (0, 2, 4))
    return r, g, b


def _rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(*(_clamp_channel(c) for c in rgb))


def _blend(fg: str, bg: str, amount: float) -> str:
    """Mischt ``fg`` mit ``amount`` Anteil in ``bg`` (0 = fg, 1 = bg)."""
    f = _hex_to_rgb(fg)
    b = _hex_to_rgb(bg)
    return _rgb_to_hex(tuple(f[i] * (1 - amount) + b[i] * amount for i in range(3)))


def relative_luminance(color: str) -> float:
    """Relative Helligkeit nach WCAG 2.x."""

    def channel(c: int) -> float:
        s = c / 255
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in _hex_to_rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(color_a: str, color_b: str) -> float:
    """Kontrastverhältnis zweier Farben (1–21)."""
    hi, lo = sorted((relative_luminance(color_a), relative_luminance(color_b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _ensure_contrast(fg: str, bg: str, minimum: float = 4.5) -> str:
    """Verschiebt ``fg`` Richtung Schwarz/Weiß, bis der Kontrast reicht."""
    if contrast_ratio(fg, bg) >= minimum:
        return fg
    target = "#000000" if relative_luminance(bg) > 0.5 else "#FFFFFF"
    for step in range(1, 21):
        candidate = _blend(target, fg, 1 - step / 20)
        if contrast_ratio(candidate, bg) >= minimum:
            return candidate
    return target


def reader_palette(scheme: str, temperature: float = 0.0) -> ReaderPalette:
    """Lesepalette für ``hell``/``sepia``/``dunkel`` und Temperatur (-1 … 1).

    Die Temperatur verschiebt den Hintergrund zwischen kalt (blau) und warm
    (rot), ohne die Helligkeit nennenswert zu verändern. Unbekannte Schemata
    fallen auf ``hell`` zurück; die Textfarbe wird bei Bedarf kontrastsicher
    nachjustiert (WCAG AA, 4.5:1).
    """
    bg, fg, muted, accent = _READER_SCHEMES.get(scheme, _READER_SCHEMES["hell"])
    try:
        temp = max(-1.0, min(1.0, float(temperature)))
    except (TypeError, ValueError):
        temp = 0.0
    shift = int(round(temp * 18))
    r, g, b = _hex_to_rgb(bg)
    background = _rgb_to_hex((r + shift, g, b - shift))
    text = _ensure_contrast(fg, background)
    muted = _ensure_contrast(muted, background, minimum=3.0)
    accent = _ensure_contrast(accent, background, minimum=4.5)
    return ReaderPalette(
        background=background,
        text=text,
        muted=muted,
        accent=accent,
        divider=_blend(text, background, 0.82),
    )
