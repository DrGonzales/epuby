"""Tests für framework-freie Autor:innen-Logik (Change add-author-management)."""

import unittest

from epuby.core.authors import (
    append_authors,
    author_name_options,
    author_signature,
    convert_author_name,
    dedupe_authors,
    format_authors,
    parse_authors,
    replace_author,
    updated_author_sort,
)


class AuthorParsingTest(unittest.TestCase):
    def test_parse_keeps_comma_and_splits_semicolon(self):
        self.assertEqual(parse_authors("Fanu, Sheridan le"), ["Fanu, Sheridan le"])
        self.assertEqual(
            parse_authors("Kang, Han; Fanu, Sheridan le"),
            ["Kang, Han", "Fanu, Sheridan le"],
        )
        self.assertEqual(parse_authors("  A ;; B ;  "), ["A", "B"])
        self.assertEqual(parse_authors(""), [])

    def test_format_joins_with_semicolon(self):
        self.assertEqual(
            format_authors(["Fanu, Sheridan le", "Han Kang"]),
            "Fanu, Sheridan le; Han Kang",
        )
        self.assertEqual(format_authors([]), "")


class AuthorSignatureTest(unittest.TestCase):
    def test_variants_share_signature(self):
        groups = [
            ("Han Kang", "Kang, Han", "HAN KANG", " kang ,  han "),
            ("Fanu, Sheridan le", "Sheridan le Fanu"),
            ("J.R.R. Tolkien", "J. R. R. Tolkien"),
            ("Müller, Anna", "Anna Muller", "anna müller"),
        ]
        for group in groups:
            with self.subTest(group=group):
                self.assertEqual(len({author_signature(n) for n in group}), 1)

    def test_order_without_comma_is_not_swapped(self):
        self.assertNotEqual(author_signature("Kang Han"), author_signature("Han Kang"))
        self.assertEqual(author_signature("Kang, Han"), author_signature("Han Kang"))

    def test_empty_name_has_empty_signature(self):
        self.assertEqual(author_signature("   "), ())
        self.assertEqual(author_signature(""), ())


class AuthorConversionTest(unittest.TestCase):
    def test_convert_both_directions(self):
        self.assertEqual(convert_author_name("Han Kang"), "Kang, Han")
        self.assertEqual(convert_author_name("Sheridan le Fanu"), "Fanu, Sheridan le")
        self.assertEqual(convert_author_name("Kang, Han"), "Han Kang")
        self.assertEqual(convert_author_name("Fanu, Sheridan le"), "Sheridan le Fanu")

    def test_convert_single_word_or_multi_comma_is_empty(self):
        self.assertEqual(convert_author_name("Platon"), "")
        self.assertEqual(convert_author_name("Smith, John, Jr."), "")
        self.assertEqual(convert_author_name("Kang,"), "")
        self.assertEqual(convert_author_name("   "), "")


class AuthorOptionsTest(unittest.TestCase):
    def test_options_contain_known_variants_and_conversion_sorted_unique(self):
        known = ["Han Kang", "Kang, Han", "HAN KANG", "Anna Müller"]
        options = author_name_options("Han Kang", known)
        self.assertEqual(options, ["HAN KANG", "Kang, Han"])
        self.assertNotIn("Han Kang", options)
        self.assertEqual(len(options), len(set(options)))

    def test_conversion_even_without_existing_variant(self):
        self.assertEqual(author_name_options("Han Kang", ["Han Kang"]), ["Kang, Han"])

    def test_no_option_for_single_word(self):
        self.assertEqual(author_name_options("Platon", ["Platon"]), [])
        self.assertEqual(author_name_options("", ["Han Kang"]), [])

    def test_case_insensitive_alphabetical_sorting(self):
        self.assertEqual(
            author_name_options("anna", ["Anna", "ANNA", "anna"]),
            ["ANNA", "Anna"],
        )


class AuthorListHelpersTest(unittest.TestCase):
    def test_replace_exact_name_and_preserve_order(self):
        self.assertEqual(
            replace_author(["X", "Han Kang", "Y"], "Han Kang", "Kang, Han"),
            ["X", "Kang, Han", "Y"],
        )
        self.assertEqual(
            replace_author(["X", "Han Kang"], "Han", "Kang"),
            ["X", "Han Kang"],
        )

    def test_replace_dedupes_target_when_already_present(self):
        self.assertEqual(
            replace_author(["Han Kang", "Müller, Anna"], "Han Kang", "Müller, Anna"),
            ["Müller, Anna"],
        )
        self.assertEqual(
            replace_author(["Müller, Anna", "X", "Han Kang"], "Han Kang", "Müller, Anna"),
            ["Müller, Anna", "X"],
        )
        self.assertEqual(
            replace_author(["Han Kang", "Han Kang"], "Han Kang", "Kang, Han"),
            ["Kang, Han"],
        )
        self.assertEqual(
            replace_author(["Han Kang"], "Han Kang", "Han Kang"),
            ["Han Kang"],
        )

    def test_append_without_duplicates(self):
        self.assertEqual(
            append_authors(["Han Kang"], ["Han Kang", " Anna Müller ", "", "Han Kang"]),
            ["Han Kang", "Anna Müller"],
        )
        self.assertEqual(append_authors([], ["A", "A", "B"]), ["A", "B"])

    def test_dedupe_preserves_first_order(self):
        self.assertEqual(dedupe_authors(["B", "A", " B ", "A", ""]), ["B", "A"])

    def test_updated_author_sort(self):
        # erster Name neu -> Sortiername folgt
        self.assertEqual(updated_author_sort(["Han Kang"], "", ["Kang, Han"]), "Kang, Han")
        # Buch ohne Autoren erhält ersten Namen
        self.assertEqual(updated_author_sort([], "", ["Anna Müller"]), "Anna Müller")
        # erster Name unverändert -> bestehender Sortiername bleibt (auch file-as)
        self.assertEqual(
            updated_author_sort(["Han Kang"], "Kang, Han", ["Han Kang", "Anna Müller"]),
            "Kang, Han",
        )
        self.assertEqual(
            updated_author_sort(["Han Kang"], "Kang, Han", ["Anna Müller"]),
            "Anna Müller",
        )
        self.assertEqual(updated_author_sort(["Han Kang"], "Kang, Han", []), "")


if __name__ == "__main__":
    unittest.main()
