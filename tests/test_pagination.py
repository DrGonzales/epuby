"""Tests für die framework-freie Seitenlogik des Readers."""

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from epuby.ui import pagination  # noqa: E402


class PageGeometryTest(unittest.TestCase):
    def test_page_count(self):
        self.assertEqual(pagination.page_count(0, 600), 1)
        self.assertEqual(pagination.page_count(600, 600), 1)
        self.assertEqual(pagination.page_count(601, 600), 2)
        self.assertEqual(pagination.page_count(1250, 600), 3)
        self.assertEqual(pagination.page_count(1000, 0), 1)
        self.assertEqual(pagination.page_count(1000, -10), 1)

    def test_page_offset_and_from_offset(self):
        self.assertEqual(pagination.page_offset(0, 600), 0)
        self.assertEqual(pagination.page_offset(3, 600), 1800)
        self.assertEqual(pagination.page_offset(-2, 600), 0)
        self.assertEqual(pagination.page_offset(2, 0), 0)
        self.assertEqual(pagination.page_from_offset(0, 600), 0)
        self.assertEqual(pagination.page_from_offset(299, 600), 0)
        self.assertEqual(pagination.page_from_offset(301, 600), 1)
        self.assertEqual(pagination.page_from_offset(1800, 600), 3)
        self.assertEqual(pagination.page_from_offset(-50, 600), 0)
        self.assertEqual(pagination.page_from_offset(500, 0), 0)

    def test_clamp_page(self):
        self.assertEqual(pagination.clamp_page(-3, 4), 0)
        self.assertEqual(pagination.clamp_page(2, 4), 2)
        self.assertEqual(pagination.clamp_page(9, 4), 3)
        self.assertEqual(pagination.clamp_page(5, 0), 0)

    def test_partial_last_page_offsets_and_mapping(self):
        self.assertEqual(pagination.page_count(601, 600), 2)
        self.assertEqual(pagination.page_offset(1, 600), 600)
        self.assertEqual(pagination.page_offset(1, 600, 601), 1)
        self.assertEqual(pagination.page_from_offset(0, 600, 601), 0)
        self.assertEqual(pagination.page_from_offset(1, 600, 601), 1)

        self.assertEqual(pagination.page_count(1201, 600), 3)
        self.assertEqual(pagination.page_offset(2, 600, 1201), 601)
        self.assertEqual(pagination.page_from_offset(600, 600, 1201), 1)
        self.assertEqual(pagination.page_from_offset(601, 600, 1201), 2)
        self.assertEqual(pagination.page_from_offset(9999, 600, 1201), 2)
        self.assertEqual(pagination.page_from_offset(500, 600, 600), 0)

    def test_page_label(self):
        self.assertEqual(pagination.page_label(0, 1), "Seite 1 von 1")
        self.assertEqual(pagination.page_label(2, 5), "Seite 3 von 5")
        self.assertEqual(pagination.page_label(99, 5), "Seite 5 von 5")


class PageNavigationTest(unittest.TestCase):
    def setUp(self):
        self.counts = [3, 1, 2]

    def test_next_within_chapter(self):
        self.assertEqual(pagination.next_position(0, 0, self.counts), (0, 1))
        self.assertEqual(pagination.next_position(2, 0, self.counts), (2, 1))

    def test_next_across_chapter_boundary(self):
        self.assertEqual(pagination.next_position(0, 2, self.counts), (1, 0))
        self.assertEqual(pagination.next_position(1, 0, self.counts), (2, 0))

    def test_next_at_book_end(self):
        self.assertIsNone(pagination.next_position(2, 1, self.counts))
        self.assertIsNone(pagination.next_position(0, 0, []))

    def test_prev_within_chapter(self):
        self.assertEqual(pagination.prev_position(0, 2, self.counts), (0, 1))
        self.assertEqual(pagination.prev_position(2, 1, self.counts), (2, 0))

    def test_prev_across_chapter_boundary(self):
        self.assertEqual(pagination.prev_position(1, 0, self.counts), (0, 2))
        self.assertEqual(pagination.prev_position(2, 0, self.counts), (1, 0))

    def test_prev_at_book_start(self):
        self.assertIsNone(pagination.prev_position(0, 0, self.counts))
        self.assertIsNone(pagination.prev_position(0, 0, []))

    def test_roundtrip_through_entire_book(self):
        positions = [(0, 0)]
        while (nxt := pagination.next_position(*positions[-1], self.counts)) is not None:
            positions.append(nxt)
        self.assertEqual(positions, [(0, 0), (0, 1), (0, 2), (1, 0), (2, 0), (2, 1)])
        backwards = [positions[-1]]
        while (prv := pagination.prev_position(*backwards[-1], self.counts)) is not None:
            backwards.append(prv)
        self.assertEqual(backwards, list(reversed(positions)))


if __name__ == "__main__":
    unittest.main()
