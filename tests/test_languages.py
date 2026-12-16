"""Tests für epuby.core.languages (kanonische Sprachcodes)."""

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from epuby.core.languages import _ISO639_2_TO_1, canonical_language  # noqa: E402


class CanonicalLanguageTest(unittest.TestCase):
    def test_two_letter_codes(self):
        for raw in ("de", "DE", "De", " de "):
            with self.subTest(raw=raw):
                self.assertEqual(canonical_language(raw), "DE")

    def test_country_and_script_subtags(self):
        self.assertEqual(canonical_language("de-DE"), "DE")
        self.assertEqual(canonical_language("de_DE"), "DE")
        self.assertEqual(canonical_language("DE-de"), "DE")
        self.assertEqual(canonical_language("de/DE"), "DE")
        self.assertEqual(canonical_language("en-US"), "EN")
        self.assertEqual(canonical_language("zh-Hans"), "ZH")

    def test_iso639_2_terminological_and_bibliographic(self):
        cases = {
            "deu": "DE",
            "ger": "DE",
            "fra": "FR",
            "fre": "FR",
            "ces": "CS",
            "cze": "CS",
            "nld": "NL",
            "dut": "NL",
            "ell": "EL",
            "gre": "EL",
            "zho": "ZH",
            "chi": "ZH",
            "slk": "SK",
            "slo": "SK",
            "ron": "RO",
            "rum": "RO",
            "kat": "KA",
            "geo": "KA",
            "eus": "EU",
            "baq": "EU",
            "sqi": "SQ",
            "alb": "SQ",
            "hye": "HY",
            "arm": "HY",
            "mya": "MY",
            "bur": "MY",
            "fas": "FA",
            "per": "FA",
            "bod": "BO",
            "tib": "BO",
            "cym": "CY",
            "wel": "CY",
            "isl": "IS",
            "ice": "IS",
            "mkd": "MK",
            "mac": "MK",
            "mri": "MI",
            "mao": "MI",
            "msa": "MS",
            "may": "MS",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(canonical_language(raw), expected)

    def test_common_three_letter_codes(self):
        cases = {"eng": "EN", "ita": "IT", "jpn": "JA", "kor": "KO", "rus": "RU"}
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(canonical_language(raw), expected)

    def test_unknown_and_non_alphabetic_codes(self):
        self.assertEqual(canonical_language("xyz"), "XYZ")
        self.assertEqual(canonical_language("und"), "UND")
        self.assertEqual(canonical_language("123"), "123")

    def test_empty_values(self):
        for raw in ("", "   "):
            with self.subTest(raw=raw):
                self.assertEqual(canonical_language(raw), "")

    def test_mapping_table_uses_short_codes(self):
        for long_code, short_code in _ISO639_2_TO_1.items():
            with self.subTest(long_code=long_code):
                self.assertEqual(len(long_code), 3)
                self.assertEqual(len(short_code), 2)
                self.assertEqual(short_code, short_code.lower())


if __name__ == "__main__":
    unittest.main()
