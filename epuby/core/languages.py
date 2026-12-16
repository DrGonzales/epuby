"""Kanonische Sprachcodes für Anzeige und Filter.

Die EPUB-Metadaten liefern Sprachcodes in sehr unterschiedlichen Schreibweisen
(``de``, ``de-DE``, ``de_DE``, ``deu``, ``ger``, ``DE``). Für Anzeige und Filter
werden sie auf einen gemeinsamen Code abgebildet, ohne die gespeicherten Rohwerte
zu verändern.
"""

from __future__ import annotations

# ISO 639-2 (B und T) -> ISO 639-1. Beide Varianten sind vertreten, weil EPUBs
# sowohl bibliografische (z. B. ``ger``) als auch terminologische Codes
# (``deu``) verwenden.
_ISO639_2_TO_1: dict[str, str] = {
    "alb": "sq",
    "sqi": "sq",
    "arm": "hy",
    "hye": "hy",
    "baq": "eu",
    "eus": "eu",
    "bur": "my",
    "mya": "my",
    "chi": "zh",
    "zho": "zh",
    "cze": "cs",
    "ces": "cs",
    "dut": "nl",
    "nld": "nl",
    "fre": "fr",
    "fra": "fr",
    "ger": "de",
    "deu": "de",
    "geo": "ka",
    "kat": "ka",
    "gre": "el",
    "ell": "el",
    "ice": "is",
    "isl": "is",
    "mac": "mk",
    "mkd": "mk",
    "mao": "mi",
    "mri": "mi",
    "may": "ms",
    "msa": "ms",
    "per": "fa",
    "fas": "fa",
    "rum": "ro",
    "ron": "ro",
    "slo": "sk",
    "slk": "sk",
    "tib": "bo",
    "bod": "bo",
    "wel": "cy",
    "cym": "cy",
    "afr": "af",
    "ara": "ar",
    "aze": "az",
    "bel": "be",
    "ben": "bn",
    "bos": "bs",
    "bul": "bg",
    "cat": "ca",
    "dan": "da",
    "eng": "en",
    "epo": "eo",
    "est": "et",
    "fin": "fi",
    "gle": "ga",
    "glg": "gl",
    "heb": "he",
    "hin": "hi",
    "hrv": "hr",
    "hun": "hu",
    "ind": "id",
    "ita": "it",
    "jpn": "ja",
    "kan": "kn",
    "kor": "ko",
    "lat": "la",
    "lav": "lv",
    "lit": "lt",
    "mal": "ml",
    "mar": "mr",
    "mon": "mn",
    "nor": "no",
    "pan": "pa",
    "pol": "pl",
    "por": "pt",
    "rus": "ru",
    "sin": "si",
    "slv": "sl",
    "som": "so",
    "srp": "sr",
    "swa": "sw",
    "swe": "sv",
    "tam": "ta",
    "tel": "te",
    "tha": "th",
    "tur": "tr",
    "ukr": "uk",
    "urd": "ur",
    "vie": "vi",
    "yid": "yi",
    "zul": "zu",
}

_SUBTAG_SEPARATORS = ("-", "_", "/")


def canonical_language(raw: str) -> str:
    """Bildet einen Sprach-Rohwert auf einen kanonischen Code ab.

    Der Primärtag (vor ``-``, ``_`` oder ``/``) wird kleingeschrieben; gängige
    ISO-639-2-Codes werden auf ihren 2-Buchstaben-Code zurückgeführt. Das
    Ergebnis wird großgeschrieben, unbekannte Codes bleiben als Primärtag groß.
    Leere oder nur aus Leerraum bestehende Werte ergeben ``""``.

    >>> [canonical_language(v) for v in ("de", "de-DE", "deu", "ger", "DE")]
    ['DE', 'DE', 'DE', 'DE', 'DE']
    """
    value = (raw or "").strip()
    if not value:
        return ""
    for separator in _SUBTAG_SEPARATORS:
        value = value.split(separator, 1)[0]
    value = value.strip()
    if not value:
        return ""
    code = value.lower()
    if len(code) == 3:
        mapped = _ISO639_2_TO_1.get(code)
        if mapped:
            return mapped.upper()
    return code.upper()
