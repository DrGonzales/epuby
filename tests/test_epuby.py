"""Tests für epuby.core (Library) und epuby.db (Repository) – M1.

Aufruf:  .venv/bin/python -m unittest discover -s tests -v
"""

import base64
import csv
import io
import shutil
import sqlite3
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from epuby.core.library import Library, import_csv, sha256_of  # noqa: E402
from epuby.core.storage import reader_cache_key  # noqa: E402
from epuby.db.repository import Repository  # noqa: E402

PNG_1PX = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)

CONTAINER = """<?xml version="1.0"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
 <rootfiles>
  <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
 </rootfiles>
</container>"""


def make_epub(
    path: Path,
    title="Testbuch",
    authors=("Autor, Test",),
    lang="de",
    date="2020-01-01",
    description="Ein Buch über Drachen und Ritter.",
    cover=True,
):
    creators = "".join(f"<dc:creator>{a}</dc:creator>" for a in authors)
    cover_item = (
        ('<item id="cover" href="cover.png" media-type="image/png" properties="cover-image"/>')
        if cover
        else ""
    )
    opf = f"""<?xml version="1.0"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">
 <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
  <dc:identifier id="uid">urn:isbn:9780000000002</dc:identifier>
  <dc:title>{title}</dc:title>
  {creators}
  <dc:language>{lang}</dc:language>
  <dc:date>{date}</dc:date>
  <dc:publisher>Testverlag</dc:publisher>
  <dc:description>{description}</dc:description>
 </metadata>
 <manifest>
  {cover_item}
  <item id="ch1" href="ch1.xhtml" media-type="application/xhtml+xml"/>
 </manifest>
 <spine><itemref idref="ch1"/></spine>
</package>"""
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("mimetype", "application/epub+zip")
        zf.writestr("META-INF/container.xml", CONTAINER)
        zf.writestr("OEBPS/content.opf", opf)
        zf.writestr("OEBPS/ch1.xhtml", "<html><body><p>Kapitel 1</p></body></html>")
        if cover:
            zf.writestr("OEBPS/cover.png", PNG_1PX)


class RepositoryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Repository(Path(self.tmp.name) / "test.db")
        self.id = self.repo.upsert_book(
            {
                "title": "Der Drachenreiter",
                "authors": ["Müller, Anna"],
                "publisher": ["Testverlag"],
                "description": "Ein Buch über Drachen.",
                "language": "de",
                "file_path": "drachen.epub",
            }
        )
        self.repo.upsert_book(
            {
                "title": "Die Vegetarierin",
                "authors": ["Kang, Han"],
                "language": "de",
                "file_path": "vegetarierin.epub",
            }
        )

    def tearDown(self):
        self.repo.close()
        self.tmp.cleanup()

    def test_insert_and_decode(self):
        b = self.repo.get_book(self.id)
        self.assertEqual(b["title"], "Der Drachenreiter")
        self.assertEqual(b["authors"], ["Müller, Anna"])
        self.assertEqual(self.repo.count(), 2)

    def test_upsert_same_path_no_duplicate(self):
        self.repo.upsert_book({"title": "Neu", "file_path": "drachen.epub"})
        self.assertEqual(self.repo.count(), 2)
        self.assertEqual(self.repo.get_book(self.id)["title"], "Neu")

    def test_fts_description_and_prefix(self):
        self.assertEqual(len(self.repo.list_books(query="drachen")), 1)
        self.assertEqual(len(self.repo.list_books(query="drach")), 1)  # Präfix
        self.assertEqual(len(self.repo.list_books(query="vegetarierin")), 1)
        self.assertEqual(len(self.repo.list_books(query="xyzabc")), 0)

    def test_author_filter(self):
        self.assertEqual(len(self.repo.list_books(author="Kang, Han")), 1)
        self.assertEqual(len(self.repo.list_books(author="Niemand")), 0)
        self.assertEqual(self.repo.authors(), ["Kang, Han", "Müller, Anna"])

    def test_update_reindexes_fts(self):
        self.repo.update_book(self.id, title="Der Ritter")
        self.assertEqual(len(self.repo.list_books(query="ritter")), 1)
        self.assertEqual(len(self.repo.list_books(query="drachenreiter")), 0)

    def test_rename_author_updates_all_books_fts_and_sort(self):
        self.repo.upsert_book(
            {
                "title": "Doppel",
                "authors": ["Müller, Anna", "Kang, Han"],
                "author_sort": "Müller, Anna",
                "file_path": "doppel.epub",
            }
        )
        changed = self.repo.rename_author("Kang, Han", "Han Kang")
        self.assertEqual(changed, 2)
        vegetarierin = self.repo.get_book(self.repo.list_books(query="vegetarierin")[0]["id"])
        self.assertEqual(vegetarierin["authors"], ["Han Kang"])
        self.assertEqual(vegetarierin["author_sort"], "Han Kang")
        doppel = self.repo.list_books(query="doppel")[0]
        self.assertEqual(doppel["authors"], ["Müller, Anna", "Han Kang"])
        self.assertEqual(doppel["author_sort"], "Müller, Anna")
        self.assertEqual(len(self.repo.list_books(author="Kang, Han")), 0)
        self.assertEqual(len(self.repo.list_books(author="Han Kang")), 2)
        self.assertEqual(len(self.repo.list_books(query="Kang")), 2)
        self.assertEqual(self.repo.author_counts(), [("Han Kang", 2), ("Müller, Anna", 2)])

    def test_rename_author_avoids_duplicate_in_same_book(self):
        self.repo.upsert_book(
            {
                "title": "Zwei Namen",
                "authors": ["Han Kang", "Müller, Anna", "Kang, Han"],
                "author_sort": "Han Kang",
                "file_path": "zwei.epub",
            }
        )
        changed = self.repo.rename_author("Kang, Han", "Müller, Anna")
        self.assertEqual(changed, 2)
        book = self.repo.list_books(query="zwei")[0]
        self.assertEqual(book["authors"], ["Han Kang", "Müller, Anna"])
        self.assertEqual(book["author_sort"], "Han Kang")  # erster Name unverändert

    def test_rename_author_exact_match_only_and_noop(self):
        self.repo.upsert_book({"title": "Kurz", "authors": ["Han"], "file_path": "kurz.epub"})
        self.repo.upsert_book({"title": "Lang", "authors": ["Han Kang"], "file_path": "lang.epub"})
        self.assertEqual(self.repo.rename_author("Han", "Han"), 0)
        self.assertEqual(self.repo.rename_author("", "X"), 0)
        self.assertEqual(self.repo.rename_author("Niemand", "X"), 0)
        self.assertEqual(self.repo.rename_author("Han", "Jin"), 1)
        kurz = self.repo.list_books(query="kurz")[0]
        lang = self.repo.list_books(query="lang")[0]
        self.assertEqual(kurz["authors"], ["Jin"])
        self.assertEqual(kurz["author_sort"], "Jin")
        self.assertEqual(lang["authors"], ["Han Kang"])

    def test_rename_author_fts_old_gone_new_found(self):
        changed = self.repo.rename_author("Müller, Anna", "Anna Schmidt")
        self.assertEqual(changed, 1)
        self.assertEqual(len(self.repo.list_books(query="Schmidt")), 1)
        self.assertEqual(len(self.repo.list_books(query="Müller")), 0)

    def test_rename_author_rollback_is_atomic(self):
        self.repo.upsert_book(
            {
                "title": "Zweite Müller",
                "authors": ["Müller, Anna"],
                "file_path": "zweite.epub",
            }
        )
        self.repo.conn.execute(
            "CREATE TRIGGER fail_rename BEFORE UPDATE ON books "
            "WHEN NEW.title = 'Zweite Müller' "
            "BEGIN SELECT RAISE(ABORT, 'boom'); END"
        )
        with self.assertRaises(sqlite3.DatabaseError):
            self.repo.rename_author("Müller, Anna", "Anna Schmidt")
        self.assertEqual(self.repo.get_book(self.id)["authors"], ["Müller, Anna"])
        self.assertEqual(self.repo.list_books(query="zweite")[0]["authors"], ["Müller, Anna"])
        self.assertEqual(len(self.repo.list_books(query="Schmidt")), 0)

    def test_delete_removes_from_fts(self):
        self.repo.delete_book(self.id)
        self.assertEqual(self.repo.count(), 1)
        self.assertEqual(len(self.repo.list_books(query="drachen")), 0)

    def test_file_hashes(self):
        self.assertFalse(self.repo.file_hashes())
        self.repo.update_book(self.id, file_hash="abc123")
        self.assertEqual(self.repo.file_hashes(), {"abc123"})

    def test_settings(self):
        self.repo.set_setting("archive_dir", "/tmp/archiv")
        self.assertEqual(self.repo.get_setting("archive_dir"), "/tmp/archiv")
        self.repo.set_setting("archive_dir", "/neu")
        self.assertEqual(self.repo.get_setting("archive_dir"), "/neu")
        self.assertEqual(self.repo.get_setting("fehlt", "std"), "std")

    def test_reading_position_roundtrip(self):
        self.assertIsNone(self.repo.get_reading_position(self.id))
        self.repo.save_reading_position(self.id, 2, 5)
        self.assertEqual(
            self.repo.get_reading_position(self.id),
            {"chapter": 2, "page": 5},
        )
        self.repo.save_reading_position(self.id, 3, 0)
        self.assertEqual(
            self.repo.get_reading_position(self.id),
            {"chapter": 3, "page": 0},
        )
        self.repo.save_reading_position(self.id, 3, -2)
        self.assertEqual(self.repo.get_reading_position(self.id)["page"], 0)

    def test_reading_position_removed_with_book(self):
        self.repo.save_reading_position(self.id, 1, 4)
        self.repo.delete_book(self.id)
        self.assertIsNone(self.repo.get_reading_position(self.id))

    def test_reader_settings_roundtrip(self):
        for key, value in (
            ("reader.scheme", "sepia"),
            ("reader.temperature", "0.4"),
            ("reader.font_size", "18"),
        ):
            self.repo.set_setting(key, value)
            self.assertEqual(self.repo.get_setting(key), value)

    def test_author_counts_scope(self):
        self.repo.upsert_book(
            {
                "title": "Nocturnes",
                "authors": ["Ishiguro, Kazuo"],
                "language": "en",
                "file_path": "nocturnes.epub",
            }
        )
        self.assertEqual(
            self.repo.author_counts(),
            [("Ishiguro, Kazuo", 1), ("Kang, Han", 1), ("Müller, Anna", 1)],
        )
        self.assertEqual(
            self.repo.author_counts(language="de"),
            [("Kang, Han", 1), ("Müller, Anna", 1)],
        )
        self.assertEqual(self.repo.author_counts(query="drachen"), [("Müller, Anna", 1)])

    def test_language_counts_scope(self):
        self.repo.upsert_book(
            {
                "title": "Nocturnes",
                "authors": ["Ishiguro, Kazuo"],
                "language": "en",
                "file_path": "nocturnes.epub",
            }
        )
        self.assertEqual(self.repo.language_counts(), [("DE", 2), ("EN", 1)])
        self.assertEqual(self.repo.language_counts(author="Kang, Han"), [("DE", 1)])
        self.assertEqual(self.repo.language_counts(query="vegetarierin"), [("DE", 1)])

    def test_count_matching_combines_query_and_filters(self):
        self.repo.upsert_book(
            {
                "title": "Nocturnes",
                "authors": ["Ishiguro, Kazuo"],
                "language": "en",
                "file_path": "nocturnes.epub",
            }
        )
        self.assertEqual(self.repo.count_matching(), 3)
        self.assertEqual(self.repo.count_matching(query="drachen"), 1)
        self.assertEqual(self.repo.count_matching(language="en"), 1)
        self.assertEqual(self.repo.count_matching(query="drachen", language="en"), 0)

    def test_counts_handle_multiple_authors_and_empty_language(self):
        self.repo.upsert_book(
            {
                "title": "Gemeinschaftswerk",
                "authors": ["Müller, Anna", "Kang, Han"],
                "language": "",
                "file_path": "gemeinsam.epub",
            }
        )
        # Ein Buch mit mehreren Autoren zählt je Autor genau einmal.
        self.assertEqual(self.repo.author_counts()[0], ("Kang, Han", 2))
        # Leere Sprache wird nicht als Option geführt, zählt aber zu „Alle".
        self.assertEqual(self.repo.language_counts(), [("DE", 2)])
        self.assertEqual(self.repo.count_matching(), 3)

    def test_language_filter_groups_variants(self):
        for i, language in enumerate(("de-DE", "deu", "ger", "de_DE")):
            self.repo.upsert_book(
                {
                    "title": f"Variante {i}",
                    "authors": ["Variant, Vera"],
                    "language": language,
                    "file_path": f"variante-{i}.epub",
                }
            )
        self.assertEqual(self.repo.language_counts(), [("DE", 6)])
        for value in ("DE", "de", "deu", "ger"):
            with self.subTest(value=value):
                self.assertEqual(len(self.repo.list_books(language=value)), 6)
        self.assertEqual(self.repo.count_matching(language="DE"), 6)

    def test_language_counts_scope_with_variants(self):
        self.repo.upsert_book(
            {
                "title": "Nocturnes",
                "authors": ["Ishiguro, Kazuo"],
                "language": "en-GB",
                "file_path": "nocturnes.epub",
            }
        )
        self.repo.upsert_book(
            {
                "title": "Variante",
                "authors": ["Kang, Han"],
                "language": "deu",
                "file_path": "variante.epub",
            }
        )
        self.assertEqual(self.repo.language_counts(), [("DE", 3), ("EN", 1)])
        self.assertEqual(self.repo.language_counts(author="Kang, Han"), [("DE", 2)])
        self.assertEqual(self.repo.language_counts(query="vegetarierin"), [("DE", 1)])
        self.assertEqual(
            self.repo.author_counts(language="DE"),
            [("Kang, Han", 2), ("Müller, Anna", 1)],
        )

    def test_language_filter_ignores_blank_values(self):
        for i, language in enumerate(("", "   ")):
            self.repo.upsert_book(
                {
                    "title": f"Ohne Sprache {i}",
                    "authors": ["Niemand"],
                    "language": language,
                    "file_path": f"leer-{i}.epub",
                }
            )
        self.assertEqual(self.repo.language_counts(), [("DE", 2)])
        self.assertEqual(self.repo.count_matching(), 4)

    def test_unknown_language_code_is_uppercased(self):
        self.repo.upsert_book(
            {
                "title": "Klingonisch",
                "authors": ["X"],
                "language": "tlh",
                "file_path": "tlh.epub",
            }
        )
        self.assertEqual(self.repo.language_counts(), [("DE", 2), ("TLH", 1)])
        self.assertEqual(len(self.repo.list_books(language="TLH")), 1)


class CollectionRepositoryTest(unittest.TestCase):
    """Sammlungen: Schema, CRUD, many-to-many-Zuordnung und Cascade."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test.db"
        self.repo = Repository(self.db_path)
        self.b1 = self.repo.upsert_book(
            {
                "title": "Eins",
                "authors": ["Müller, Anna"],
                "language": "de",
                "file_path": "eins.epub",
            }
        )
        self.b2 = self.repo.upsert_book(
            {
                "title": "Zwei",
                "authors": ["Kang, Han"],
                "language": "en",
                "file_path": "zwei.epub",
            }
        )
        self.b3 = self.repo.upsert_book(
            {
                "title": "Drei",
                "authors": ["Müller, Anna"],
                "language": "de",
                "file_path": "drei.epub",
            }
        )

    def tearDown(self):
        self.repo.close()
        self.tmp.cleanup()

    def test_old_db_without_collections_tables_gets_them_on_open(self):
        self.repo.conn.execute("DROP TABLE book_collections")
        self.repo.conn.execute("DROP TABLE collections")
        self.repo.conn.commit()
        self.repo.close()
        self.repo = Repository(self.db_path)
        tables = {
            r["name"]
            for r in self.repo.conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        self.assertIn("collections", tables)
        self.assertIn("book_collections", tables)
        self.assertEqual(self.repo.list_collections(), [])

    def test_create_list_sorted_and_trimmed(self):
        self.repo.create_collection("  Urlaub  ")
        self.repo.create_collection("alpha")
        self.repo.create_collection("Bücher")
        self.assertEqual(
            [c["name"] for c in self.repo.list_collections()],
            ["alpha", "Bücher", "Urlaub"],
        )
        self.assertTrue(all(c["count"] == 0 for c in self.repo.list_collections()))

    def test_empty_and_duplicate_names_rejected(self):
        cid = self.repo.create_collection("Urlaub")
        for bad in ("", "   ", "urlaub", " URLAUB "):
            with self.subTest(name=bad):
                with self.assertRaises(ValueError):
                    self.repo.create_collection(bad)
        # Unicode-casefold, nicht nur SQLite-NOCASE
        self.repo.create_collection("Bücher")
        with self.assertRaises(ValueError):
            self.repo.create_collection("bücher")
        self.assertEqual(len(self.repo.list_collections()), 2)
        self.assertEqual(self.repo.list_collections()[1]["id"], cid)

    def test_rename_keeps_assignments_and_rejects_duplicates(self):
        cid = self.repo.create_collection("Urlaub")
        other = self.repo.create_collection("Lesekreis")
        self.repo.add_books_to_collection(cid, [self.b1, self.b2])
        self.assertFalse(self.repo.rename_collection(cid, " Urlaub "))
        self.assertTrue(self.repo.rename_collection(cid, "Sommer"))
        self.assertEqual(self.repo.collections_for_book(self.b1), ["Sommer"])
        with self.assertRaises(ValueError):
            self.repo.rename_collection(cid, "lesekreis")
        with self.assertRaises(ValueError):
            self.repo.rename_collection(cid, "   ")
        with self.assertRaises(ValueError):
            self.repo.rename_collection(9999, "X")
        collections = {c["id"]: c for c in self.repo.list_collections()}
        self.assertEqual(collections[cid]["name"], "Sommer")
        self.assertEqual(collections[cid]["count"], 2)
        self.assertEqual(collections[other]["name"], "Lesekreis")

    def test_add_remove_many_to_many_and_idempotent(self):
        c1 = self.repo.create_collection("Urlaub")
        c2 = self.repo.create_collection("Lesekreis")
        self.assertEqual(self.repo.add_books_to_collection(c1, [self.b1, self.b2]), 2)
        self.assertEqual(self.repo.add_books_to_collection(c1, [self.b2, self.b3]), 1)
        self.assertEqual(self.repo.add_books_to_collection(c1, [self.b1]), 0)
        self.assertEqual(self.repo.add_books_to_collection(c2, [self.b1]), 1)
        self.assertEqual(self.repo.collection_book_ids(c1), {self.b1, self.b2, self.b3})
        self.assertEqual(self.repo.collections_for_book(self.b1), ["Lesekreis", "Urlaub"])
        counts = {c["name"]: c["count"] for c in self.repo.list_collections()}
        self.assertEqual(counts, {"Urlaub": 3, "Lesekreis": 1})
        self.assertEqual(self.repo.remove_books_from_collection(c1, [self.b1, self.b3]), 2)
        self.assertEqual(self.repo.remove_books_from_collection(c1, [self.b1]), 0)
        self.assertEqual(self.repo.collections_for_book(self.b1), ["Lesekreis"])
        self.assertEqual(self.repo.collection_book_ids(c1), {self.b2})
        with self.assertRaises(ValueError):
            self.repo.add_books_to_collection(9999, [self.b1])

    def test_delete_collection_removes_only_assignments(self):
        c = self.repo.create_collection("Urlaub")
        keep = self.repo.create_collection("Lesekreis")
        self.repo.add_books_to_collection(c, [self.b1, self.b2])
        self.repo.add_books_to_collection(keep, [self.b1])
        self.repo.delete_collection(c)
        self.assertEqual([x["name"] for x in self.repo.list_collections()], ["Lesekreis"])
        self.assertEqual(self.repo.collections_for_book(self.b1), ["Lesekreis"])
        self.assertEqual(self.repo.collections_for_book(self.b2), [])
        self.assertEqual(self.repo.count(), 3)

    def test_delete_book_removes_only_its_assignments(self):
        c1 = self.repo.create_collection("Urlaub")
        c2 = self.repo.create_collection("Lesekreis")
        self.repo.add_books_to_collection(c1, [self.b1, self.b2])
        self.repo.add_books_to_collection(c2, [self.b1, self.b3])
        self.repo.delete_book(self.b1)
        self.assertEqual(self.repo.collections_for_book(self.b1), [])
        self.assertEqual(self.repo.collection_book_ids(c1), {self.b2})
        self.assertEqual(self.repo.collection_book_ids(c2), {self.b3})
        counts = {c["name"]: c["count"] for c in self.repo.list_collections()}
        self.assertEqual(counts, {"Urlaub": 1, "Lesekreis": 1})

    def test_existing_book_ids_returns_only_existing_deduplicated(self):
        self.assertEqual(self.repo.existing_book_ids([]), set())
        self.assertEqual(
            self.repo.existing_book_ids([self.b1, self.b3, self.b1, 9999]), {self.b1, self.b3}
        )

    def test_filter_by_collection_combines_with_other_filters(self):
        c1 = self.repo.create_collection("Urlaub")
        c2 = self.repo.create_collection("Lesekreis")
        self.repo.add_books_to_collection(c1, [self.b1, self.b2])
        self.repo.add_books_to_collection(c2, [self.b2, self.b3])
        self.assertEqual(
            [b["id"] for b in self.repo.list_books(collection_id=c1)], [self.b1, self.b2]
        )
        self.assertEqual(
            [b["id"] for b in self.repo.list_books(query="Zwei", collection_id=c1)],
            [self.b2],
        )
        self.assertEqual(
            [b["id"] for b in self.repo.list_books(query="Zwei", collection_id=c2)],
            [self.b2],
        )
        self.assertEqual(
            [b["id"] for b in self.repo.list_books(author="Müller, Anna", collection_id=c2)],
            [self.b3],
        )
        self.assertEqual(
            [b["id"] for b in self.repo.list_books(language="de", collection_id=c1)],
            [self.b1],
        )
        self.assertEqual(self.repo.count_matching(collection_id=c1), 2)
        self.assertEqual(self.repo.count_matching(author="Müller, Anna", collection_id=c2), 1)
        self.assertEqual(self.repo.count_matching(query="Drei", collection_id=c1), 0)

    def test_collection_counts_respect_search_and_other_filters(self):
        c1 = self.repo.create_collection("Urlaub")
        c2 = self.repo.create_collection("Lesekreis")
        c3 = self.repo.create_collection("Leer")
        self.repo.add_books_to_collection(c1, [self.b1, self.b2])
        self.repo.add_books_to_collection(c2, [self.b2, self.b3])
        self.assertEqual(
            self.repo.collection_counts(),
            [(c3, "Leer", 0), (c2, "Lesekreis", 2), (c1, "Urlaub", 2)],
        )
        self.assertEqual(
            {name: n for _, name, n in self.repo.collection_counts(query="Zwei")},
            {"Urlaub": 1, "Lesekreis": 1, "Leer": 0},
        )
        self.assertEqual(
            {name: n for _, name, n in self.repo.collection_counts(author="Müller, Anna")},
            {"Urlaub": 1, "Lesekreis": 1, "Leer": 0},
        )
        self.assertEqual(
            {name: n for _, name, n in self.repo.collection_counts(language="en")},
            {"Urlaub": 1, "Lesekreis": 1, "Leer": 0},
        )
        self.assertEqual(
            {name: n for _, name, n in self.repo.collection_counts(query="Drei", language="en")},
            {"Urlaub": 0, "Lesekreis": 0, "Leer": 0},
        )

    def test_author_and_language_counts_include_collection_scope(self):
        c1 = self.repo.create_collection("Urlaub")
        c2 = self.repo.create_collection("Lesekreis")
        self.repo.add_books_to_collection(c1, [self.b1, self.b2])
        self.repo.add_books_to_collection(c2, [self.b2, self.b3])
        self.assertEqual(
            self.repo.author_counts(collection_id=c1),
            [("Kang, Han", 1), ("Müller, Anna", 1)],
        )
        self.assertEqual(
            self.repo.author_counts(query="Zwei", collection_id=c1),
            [("Kang, Han", 1)],
        )
        self.assertEqual(
            self.repo.author_counts(language="de", collection_id=c2),
            [("Müller, Anna", 1)],
        )
        self.assertEqual(
            self.repo.language_counts(collection_id=c1),
            [("DE", 1), ("EN", 1)],
        )
        self.assertEqual(
            self.repo.language_counts(author="Müller, Anna", collection_id=c2),
            [("DE", 1)],
        )


class LibraryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.archive = root / "archive"
        self.archive.mkdir()
        self.data = root / "data"
        make_epub(self.archive / "buch1.epub", title="Drachenbuch", authors=("Müller, Anna",))
        make_epub(
            self.archive / "buch2.epub", title="Ritterbuch", authors=("Kang, Han",), cover=False
        )
        self.lib = Library(self.archive, self.data)

    def tearDown(self):
        self.lib.close()
        self.tmp.cleanup()

    def test_books_filter_by_collection(self):
        self.lib.sync()
        books = self.lib.books()
        cid = self.lib.repo.create_collection("Urlaub")
        self.lib.repo.add_books_to_collection(cid, [books[0].id])
        filtered = self.lib.books(collection_id=cid)
        self.assertEqual([b.id for b in filtered], [books[0].id])
        self.assertEqual(len(self.lib.books(collection_id=9999)), 0)

    def test_sync_imports_and_caches_covers(self):
        stats = self.lib.sync()
        self.assertEqual(stats["added"], 2)
        books = self.lib.books()
        self.assertEqual(len(books), 2)
        with_cover = [b for b in books if b.has_cover]
        self.assertEqual(len(with_cover), 1)
        self.assertTrue((self.data / with_cover[0].cover_src).exists())
        self.assertTrue(list((self.data / "covers").iterdir()))

    def test_edits_persist_across_instances(self):
        self.lib.sync()
        b = self.lib.books(query="drachen")[0]
        self.lib.save_edits(
            b.id,
            "Drachenbuch (Überarbeitet)",
            ["Müller, Anna"],
            "Drachen-Saga",
            ["fantasy", "favorit"],
        )
        self.lib.close()
        lib2 = Library(self.archive, self.data)
        b2 = lib2.get(b.id)
        self.assertEqual(b2.series, "Drachen-Saga")
        self.assertEqual(b2.tags, ["fantasy", "favorit"])
        self.assertEqual(len(lib2.books(query="fantasy")), 1)  # Tags im FTS
        lib2.close()
        self.lib = Library(self.archive, self.data)  # für tearDown

    def test_resync_unchanged_and_manual_fields_kept(self):
        self.lib.sync()
        b = self.lib.books()[0]
        self.lib.save_edits(b.id, b.title, b.authors, "Serie X", ["tag1"])
        stats = self.lib.sync()
        self.assertEqual(stats["unchanged"], 2)
        self.assertEqual(self.lib.get(b.id).series, "Serie X")

    def test_changed_file_updated_removed_file_deleted(self):
        self.lib.sync()
        (self.archive / "buch2.epub").unlink()
        make_epub(
            self.archive / "buch1.epub",
            title="Drachenbuch Neuauflage",
            authors=("Müller, Anna",),
            date="2024-05-05",
        )
        stats = self.lib.sync()
        self.assertEqual(stats["removed"], 1)
        self.assertEqual(stats["updated"], 1)
        self.assertEqual(self.lib.repo.count(), 1)
        self.assertEqual(self.lib.books()[0].title, "Drachenbuch Neuauflage")

    def test_delete_moves_to_trash_and_stays_out_of_sync(self):
        self.lib.sync()
        b = self.lib.books(query="drachen")[0]
        target = self.lib.delete(b)
        self.assertEqual(target.parent, self.archive / ".trash")
        self.assertTrue(target.exists())
        self.assertFalse(b.path.exists())
        self.assertEqual(self.lib.repo.count(), 1)
        self.assertIsNone(self.lib.get(b.id))
        # Sync ignoriert den Papierkorb: Buch kommt nicht zurück
        stats = self.lib.sync()
        self.assertEqual(stats["added"], 0)
        self.assertEqual(self.lib.repo.count(), 1)

    def _make_reader_cache(self, book) -> Path:
        cache = self.data / "reader" / reader_cache_key(book.path)
        cache.mkdir(parents=True, exist_ok=True)
        (cache / "marker.txt").write_text("cache", encoding="utf-8")
        return cache

    def test_delete_removes_unreferenced_cover_and_reader_cache(self):
        self.lib.sync()
        book = self.lib.books(query="drachen")[0]
        cover = self.data / book.cover_src
        cache = self._make_reader_cache(book)
        old_trash = self.archive / ".trash" / "alt.epub"
        old_trash.parent.mkdir(parents=True)
        old_trash.write_bytes(b"alt")

        target = self.lib.delete(book)

        self.assertTrue(target.exists())
        self.assertFalse(cover.exists())
        self.assertFalse(cache.exists())
        self.assertEqual(old_trash.read_bytes(), b"alt")
        self.assertIsNone(self.lib.get(book.id))

    def test_delete_keeps_cover_referenced_by_another_book(self):
        self.lib.sync()
        book = self.lib.books(query="drachen")[0]
        other = next(b for b in self.lib.books() if b.title == "Ritterbuch")
        self.lib.repo.update_book(other.id, cover_path=book.cover_src)
        cover = self.data / book.cover_src
        cache = self._make_reader_cache(book)

        self.lib.delete(book)

        self.assertTrue(cover.exists())
        self.assertFalse(cache.exists())

    def test_delete_survives_cleanup_errors(self):
        self.lib.sync()
        book = self.lib.books(query="drachen")[0]
        cover = self.data / book.cover_src
        cache = self._make_reader_cache(book)
        with (
            mock.patch.object(
                self.lib, "_remove_reader_cache_for", side_effect=OSError("cache kaputt")
            ),
            mock.patch.object(
                self.lib, "_remove_cover_if_unreferenced", side_effect=OSError("cover kaputt")
            ),
            self.assertLogs("epuby.core.library", level="ERROR"),
        ):
            target = self.lib.delete(book)

        self.assertTrue(target.exists())
        self.assertIsNone(self.lib.get(book.id))
        self.assertFalse(book.path.exists())
        # Die Cleanup-Helfer wurden übersprungen; Fehler dürfen das Löschen nicht verhindern.
        self.assertTrue(cover.exists())
        self.assertTrue(cache.exists())

    def test_sync_replaced_epub_cleans_old_cover_and_reader_cache(self):
        self.lib.sync()
        old = self.lib.books(query="drachen")[0]
        old_cover = self.data / old.cover_src
        old_cache = self._make_reader_cache(old)
        make_epub(
            self.archive / "buch1.epub",
            title="Drachenbuch Neuauflage",
            authors=("Müller, Anna",),
            date="2024-05-05",
        )

        stats = self.lib.sync()

        new = self.lib.books(query="drachen")[0]
        self.assertEqual(stats["updated"], 1)
        self.assertNotEqual(new.cover_src, old.cover_src)
        self.assertTrue((self.data / new.cover_src).exists())
        self.assertFalse(old_cover.exists())
        self.assertFalse(old_cache.exists())

    def test_sync_removed_epub_cleans_cover_and_reader_cache(self):
        self.lib.sync()
        book = self.lib.books(query="drachen")[0]
        cover = self.data / book.cover_src
        cache = self._make_reader_cache(book)
        old_trash = self.archive / ".trash" / "alt.epub"
        old_trash.parent.mkdir(parents=True)
        old_trash.write_bytes(b"alt")
        (self.archive / "buch1.epub").unlink()

        stats = self.lib.sync()

        self.assertEqual(stats["removed"], 1)
        self.assertIsNone(self.lib.get(book.id))
        self.assertFalse(cover.exists())
        self.assertFalse(cache.exists())
        self.assertEqual(old_trash.read_bytes(), b"alt")

    def test_sync_repairs_missing_cover_of_unchanged_epub(self):
        self.lib.sync()
        book = self.lib.books(query="drachen")[0]
        cover = self.data / book.cover_src
        cover.unlink()
        self.assertFalse(cover.exists())

        stats = self.lib.sync()

        self.assertEqual(stats["unchanged"], 2)
        self.assertEqual(stats["covers_repaired"], 1)
        self.assertTrue(cover.exists())
        self.assertTrue(self.lib.get(book.id).has_cover)
        self.assertEqual((self.data / self.lib.get(book.id).cover_src).read_bytes(), PNG_1PX)

    def test_delete_collision_numbers_file(self):
        self.lib.sync()
        b = self.lib.books(query="drachen")[0]
        t1 = self.lib.delete(b)
        make_epub(self.archive / b.path.name, title="Drachenbuch", authors=("Müller, Anna",))
        self.lib.sync()
        b2 = self.lib.books(query="drachen")[0]
        t2 = self.lib.delete(b2)
        self.assertEqual(t2.name, f"{t1.stem} (2){t1.suffix}")
        self.assertTrue(t1.exists())

    def test_export_copies_and_handles_collision(self):
        self.lib.sync()
        b = self.lib.books()[0]
        target = Path(self.tmp.name) / "export" / "ziel.epub"
        out = self.lib.export(b, target)
        self.assertEqual(out.read_bytes(), b.path.read_bytes())
        out2 = self.lib.export(b, target)
        self.assertEqual(out2.name, "ziel (2).epub")
        self.assertEqual(sha256_of(out), sha256_of(b.path))

    def test_hash(self):
        h = sha256_of(self.archive / "buch1.epub")
        self.assertEqual(len(h), 64)

    def test_export_sets_timestamp(self):
        self.lib.sync()
        b = self.lib.books()[0]
        self.assertEqual(b.last_exported, "")
        target = Path(self.tmp.name) / "export" / "ziel.epub"
        self.lib.export(b, target)
        self.assertNotEqual(self.lib.get(b.id).last_exported, "")


class ExportTimestampTest(unittest.TestCase):
    """Schema-Migration (Alt-DB ohne Spalte) und mark_exported."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test.db"

    def tearDown(self):
        self.tmp.cleanup()

    def test_migration_adds_column_to_old_db(self):
        repo = Repository(self.db_path)
        book_id = repo.upsert_book({"title": "Altbestand", "file_path": "alt.epub"})
        # Alt-Schema simulieren: Spalte entfernen, DB schließen
        repo.conn.execute("ALTER TABLE books DROP COLUMN last_exported_at")
        repo.conn.commit()
        repo.close()
        repo2 = Repository(self.db_path)  # Migration muss greifen
        try:
            cols = {r["name"] for r in repo2.conn.execute("PRAGMA table_info(books)")}
            self.assertIn("last_exported_at", cols)
            self.assertEqual(repo2.get_book(book_id)["title"], "Altbestand")
            repo2.mark_exported([book_id])
            self.assertTrue(repo2.get_book(book_id)["last_exported_at"])
        finally:
            repo2.close()

    def test_mark_exported(self):
        repo = Repository(self.db_path)
        try:
            id1 = repo.upsert_book({"title": "Eins", "file_path": "eins.epub"})
            id2 = repo.upsert_book({"title": "Zwei", "file_path": "zwei.epub"})
            repo.mark_exported([id1, id2])
            self.assertTrue(repo.get_book(id1)["last_exported_at"])
            self.assertTrue(repo.get_book(id2)["last_exported_at"])
            before = repo.get_book(id1)["last_exported_at"]
            repo.mark_exported([])  # No-Op, kein Fehler
            self.assertEqual(repo.get_book(id1)["last_exported_at"], before)
        finally:
            repo.close()


class ReadingPositionMigrationTest(unittest.TestCase):
    """Additive Migration: Alte Lesepositionen mit Scroll-Offset erhalten Kapitel."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test.db"

    def tearDown(self):
        self.tmp.cleanup()

    def test_migration_adds_page_column_to_old_db(self):
        repo = Repository(self.db_path)
        book_id = repo.upsert_book({"title": "Altbestand", "file_path": "alt.epub"})
        repo.conn.execute(
            "INSERT INTO reading_positions(book_id, chapter, scroll_offset) VALUES(?, ?, ?)",
            (book_id, 2, 120.5),
        )
        # Alt-Schema simulieren: Spalte entfernen, DB schließen
        repo.conn.execute("ALTER TABLE reading_positions DROP COLUMN page")
        repo.conn.commit()
        repo.close()
        repo2 = Repository(self.db_path)  # Migration muss greifen
        try:
            cols = {r["name"] for r in repo2.conn.execute("PRAGMA table_info(reading_positions)")}
            self.assertIn("page", cols)
            self.assertEqual(
                repo2.get_reading_position(book_id),
                {"chapter": 2, "page": 0},
            )
            row = repo2.conn.execute(
                "SELECT scroll_offset FROM reading_positions WHERE book_id = ?", (book_id,)
            ).fetchone()
            self.assertEqual(row["scroll_offset"], 120.5)
            repo2.save_reading_position(book_id, 3, 4)
            self.assertEqual(
                repo2.get_reading_position(book_id),
                {"chapter": 3, "page": 4},
            )
        finally:
            repo2.close()


class BulkOperationsTest(unittest.TestCase):
    """export_many / save_edits_many / delete_many (Todo 10, Spec-Deltas)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.archive = root / "archive"
        self.archive.mkdir()
        self.data = root / "data"
        for i, title in enumerate(("Drachenbuch", "Ritterbuch", "Seefahrtbuch"), start=1):
            make_epub(self.archive / f"buch{i}.epub", title=title, authors=("Müller, Anna",))
        self.lib = Library(self.archive, self.data)
        self.lib.sync()

    def tearDown(self):
        self.lib.close()
        self.tmp.cleanup()

    def test_export_many_copies_and_marks(self):
        books = self.lib.books()
        target_dir = Path(self.tmp.name) / "export"
        result = self.lib.export_many(books, target_dir)
        self.assertEqual(len(result["exported"]), 3)
        self.assertEqual(result["failed"], [])
        for path in result["exported"]:
            self.assertTrue(path.exists())
        for b in books:
            self.assertTrue(b.path.exists())  # Originale bleiben
            self.assertNotEqual(self.lib.get(b.id).last_exported, "")

    def test_copy_books_marks_nothing(self):
        books = self.lib.books()
        result = self.lib.copy_books(books, Path(self.tmp.name) / "copy")
        self.assertEqual(len(result["exported"]), 3)
        self.assertEqual(set(result["ok_ids"]), {b.id for b in books})
        for b in books:
            self.assertEqual(self.lib.get(b.id).last_exported, "")

    def test_export_many_collision_numbers(self):
        books = self.lib.books()[:1]
        target_dir = Path(self.tmp.name) / "export"
        target_dir.mkdir()
        first = target_dir / books[0].suggested_filename()
        first.write_bytes(b"bestehend")
        result = self.lib.export_many(books, target_dir)
        self.assertEqual(result["exported"][0].name, f"{first.stem} (2){first.suffix}")
        self.assertEqual(first.read_bytes(), b"bestehend")

    def test_export_many_partial_failure(self):
        books = self.lib.books()
        books[0].path.unlink()  # Datei fehlt -> Teilausfall
        result = self.lib.export_many(books, Path(self.tmp.name) / "export")
        self.assertEqual(len(result["exported"]), 2)
        self.assertEqual(len(result["failed"]), 1)
        self.assertEqual(result["failed"][0][0], books[0].title)
        self.assertEqual(self.lib.get(books[0].id).last_exported, "")
        self.assertNotEqual(self.lib.get(books[1].id).last_exported, "")

    def test_save_edits_many_only_filled_fields(self):
        ids = [b.id for b in self.lib.books()]
        changed = self.lib.save_edits_many(ids, series="Saga X", tags=None)
        self.assertEqual(changed, 3)
        for b in self.lib.books():
            self.assertEqual(b.series, "Saga X")
            self.assertEqual(b.tags, [])  # leeres Feld ändert nichts
        self.lib.save_edits_many(ids, series="", tags=["urlaub", "favorit"])
        for b in self.lib.books():
            self.assertEqual(b.series, "Saga X")  # unverändert
            self.assertEqual(b.tags, ["urlaub", "favorit"])  # ersetzt
        self.assertEqual(len(self.lib.books(query="urlaub")), 3)  # FTS sofort wirksam

    def test_rename_author_in_library_keeps_epub_unchanged(self):
        epub_paths = sorted(self.archive.glob("*.epub"))
        before = {p.name: sha256_of(p) for p in epub_paths}
        changed = self.lib.rename_author("Müller, Anna", "Anna Schmidt")
        self.assertEqual(changed, 3)
        for p in epub_paths:
            self.assertEqual(sha256_of(p), before[p.name])
        for book in self.lib.books():
            self.assertEqual(book.authors, ["Anna Schmidt"])
            self.assertEqual(book.author_sort, "Anna Schmidt")
        self.assertEqual(self.lib.books(author="Müller, Anna"), [])
        self.assertEqual(len(self.lib.books(author="Anna Schmidt")), 3)
        self.assertEqual(len(self.lib.books(query="Schmidt")), 3)
        self.assertEqual(len(self.lib.books(query="Müller")), 0)

    def test_save_edits_many_authors_add_without_duplicates(self):
        ids = [b.id for b in self.lib.books()]
        changed = self.lib.save_edits_many(ids, authors=["Han Kang", "Müller, Anna", "Han Kang"])
        self.assertEqual(changed, 3)
        for book in self.lib.books():
            self.assertEqual(book.authors, ["Müller, Anna", "Han Kang"])
            self.assertEqual(book.author_sort, "Müller, Anna")
        self.assertEqual(self.lib.save_edits_many(ids, authors=["Han Kang"]), 0)
        for book in self.lib.books():
            self.assertEqual(book.authors, ["Müller, Anna", "Han Kang"])

    def test_save_edits_many_authors_replace_explicit_and_sort(self):
        ids = [b.id for b in self.lib.books()]
        first = ids[0]
        self.lib.repo.update_book(first, authors=[], author_sort="")
        changed = self.lib.save_edits_many(
            ids, authors=["Anna Müller", "Han Kang", "Anna Müller"], replace_authors=True
        )
        self.assertEqual(changed, 3)
        for book in self.lib.books():
            self.assertEqual(book.authors, ["Anna Müller", "Han Kang"])
            self.assertEqual(book.author_sort, "Anna Müller")
        self.assertEqual(
            self.lib.save_edits_many(
                ids, authors=["Anna Müller", "Han Kang"], replace_authors=True
            ),
            0,
        )
        self.assertEqual(len(self.lib.books(query="Anna")), 3)

    def test_save_edits_many_empty_authors_never_changes_even_with_replace(self):
        ids = [b.id for b in self.lib.books()]
        self.assertEqual(self.lib.save_edits_many(ids, authors=[], replace_authors=True), 0)
        self.assertEqual(self.lib.save_edits_many(ids, authors=["  "], replace_authors=True), 0)
        for book in self.lib.books():
            self.assertEqual(book.authors, ["Müller, Anna"])

    def test_save_edits_many_authors_only_unchanged_first_keeps_author_sort(self):
        ids = [b.id for b in self.lib.books()]
        self.lib.repo.update_book(ids[0], author_sort="Müller, Anna Sort")
        changed = self.lib.save_edits_many(ids[:1], authors=["Han Kang"])
        self.assertEqual(changed, 1)
        book = self.lib.get(ids[0])
        self.assertEqual(book.authors, ["Müller, Anna", "Han Kang"])
        self.assertEqual(book.author_sort, "Müller, Anna Sort")

    def test_save_edits_many_empty_is_noop(self):
        ids = [b.id for b in self.lib.books()]
        self.assertEqual(self.lib.save_edits_many(ids, series=None, tags=None), 0)
        self.assertEqual(self.lib.save_edits_many(ids, series="  ", tags=["  "]), 0)

    def test_delete_many_moves_all_to_trash(self):
        books = self.lib.books()
        paths = self.lib.delete_many(books)
        self.assertEqual(len(paths), 3)
        for p in paths:
            self.assertEqual(p.parent, self.archive / ".trash")
            self.assertTrue(p.exists())
        self.assertEqual(self.lib.repo.count(), 0)
        stats = self.lib.sync()
        self.assertEqual(stats["added"], 0)  # Papierkorb wird ignoriert


class ReaderTest(unittest.TestCase):
    def _make_multi_epub(self, path: Path):
        opf = """<?xml version="1.0"?>
<package xmlns="http://www.idpf.org/2007/opf" version="2.0" unique-identifier="uid">
 <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
  <dc:identifier id="uid">urn:isbn:9780000000002</dc:identifier>
  <dc:title>Lesetest</dc:title><dc:language>de</dc:language>
 </metadata>
 <manifest>
  <item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>
  <item id="c1" href="ch1.xhtml" media-type="application/xhtml+xml"/>
  <item id="c2" href="ch2.xhtml" media-type="application/xhtml+xml"/>
  <item id="pic" href="images/pic.png" media-type="image/png"/>
 </manifest>
 <spine toc="ncx"><itemref idref="c1"/><itemref idref="c2"/></spine>
</package>"""
        ncx = """<?xml version="1.0"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/">
 <navMap>
  <navPoint><navLabel><text>Der Anfang</text></navLabel><content src="ch1.xhtml"/></navPoint>
  <navPoint><navLabel><text>Das Ende</text></navLabel><content src="ch2.xhtml"/></navPoint>
 </navMap>
</ncx>"""
        ch1 = (
            "<html><body><h1>Kapitel Eins</h1><p>Es war <em>eine</em> dunkle "
            "<strong>Sturm</strong>nacht.</p>"
            '<img src="images/pic.png" alt="Bild"/></body></html>'
        )
        ch2 = "<html><body><h1>Kapitel Zwei</h1><p>Fortsetzung folgt.</p></body></html>"
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("META-INF/container.xml", CONTAINER)
            zf.writestr("OEBPS/content.opf", opf)
            zf.writestr("OEBPS/toc.ncx", ncx)
            zf.writestr("OEBPS/ch1.xhtml", ch1)
            zf.writestr("OEBPS/ch2.xhtml", ch2)
            zf.writestr("OEBPS/images/pic.png", PNG_1PX)

    def _make_chapters_epub(self, path: Path, titles: list[str], with_toc: bool = True):
        items = "".join(
            f'<item id="c{i}" href="ch{i}.xhtml" media-type="application/xhtml+xml"/>'
            for i in range(len(titles))
        )
        spine = "".join(f'<itemref idref="c{i}"/>' for i in range(len(titles)))
        toc_attr = ""
        ncx_item = ""
        if with_toc:
            toc_attr = ' toc="ncx"'
            ncx_item = '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>'
        opf = f"""<?xml version="1.0"?>
<package xmlns="http://www.idpf.org/2007/opf" version="2.0" unique-identifier="uid">
 <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
  <dc:identifier id="uid">urn:isbn:9780000000002</dc:identifier>
  <dc:title>Lesetest</dc:title><dc:language>de</dc:language>
 </metadata>
 <manifest>{ncx_item}{items}</manifest>
 <spine{toc_attr}>{spine}</spine>
</package>"""
        ncx = ""
        if with_toc:
            points = "".join(
                f"<navPoint><navLabel><text>{title}</text></navLabel>"
                f'<content src="ch{i}.xhtml"/></navPoint>'
                for i, title in enumerate(titles)
            )
            ncx = (
                '<?xml version="1.0"?>'
                '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/">'
                f"<navMap>{points}</navMap></ncx>"
            )
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("META-INF/container.xml", CONTAINER)
            zf.writestr("OEBPS/content.opf", opf)
            if with_toc:
                zf.writestr("OEBPS/toc.ncx", ncx)
            for i, title in enumerate(titles):
                zf.writestr(
                    f"OEBPS/ch{i}.xhtml",
                    f"<html><body><h1>{title}</h1><p>Text.</p></body></html>",
                )

    def test_first_content_index_skips_frontmatter(self):
        from epuby.core.reader import EpubReader

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            epub = root / "frontmatter.epub"
            self._make_chapters_epub(
                epub,
                ["Cover", "Impressum", "Inhaltsverzeichnis", "Der Anfang", "Das Ende"],
            )
            reader = EpubReader(epub, root / "data")
            self.assertEqual(reader.first_content_index(), 3)

    def test_first_content_index_all_frontmatter(self):
        from epuby.core.reader import EpubReader

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            epub = root / "nurfrontmatter.epub"
            self._make_chapters_epub(epub, ["Cover", "Impressum", "Copyright 2026"])
            reader = EpubReader(epub, root / "data")
            self.assertEqual(reader.first_content_index(), 0)

    def test_first_content_index_without_toc(self):
        from epuby.core.reader import EpubReader

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            epub = root / "ohnetoc.epub"
            self._make_chapters_epub(epub, ["Impressum", "Der Anfang"], with_toc=False)
            reader = EpubReader(epub, root / "data")
            self.assertEqual(reader.chapters[0].title, "Kapitel 1")
            self.assertEqual(reader.first_content_index(), 0)

    def test_first_content_index_normal_start(self):
        from epuby.core.reader import EpubReader

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            epub = root / "normal.epub"
            self._make_chapters_epub(epub, ["Kapitel Eins", "Kapitel Zwei"])
            reader = EpubReader(epub, root / "data")
            self.assertEqual(reader.first_content_index(), 0)

    def test_chapters_toc_markdown_images(self):
        from epuby.core.reader import EpubReader

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            epub = root / "lesetest.epub"
            self._make_multi_epub(epub)
            reader = EpubReader(epub, root / "data")
            self.assertEqual(len(reader.chapters), 2)
            self.assertEqual(reader.chapters[0].title, "Der Anfang")
            self.assertEqual(reader.chapters[1].title, "Das Ende")
            md = reader.chapter_markdown(0)
            self.assertIn("# Kapitel Eins", md)
            self.assertIn("*eine*", md)
            self.assertIn("**Sturm**", md)
            self.assertIn(
                f"reader/lesetest_{epub.stat().st_size}_{int(epub.stat().st_mtime)}/OEBPS/images/pic.png",
                md,
            )
            self.assertTrue((reader.extract_dir / "OEBPS/ch1.xhtml").exists())
            # interne Links (Inhaltsverzeichnis) einem Kapitel zuordnen
            self.assertEqual(reader.find_chapter("ch2.xhtml", relative_to="OEBPS/ch1.xhtml"), 1)
            self.assertIsNone(reader.find_chapter("gibtsnicht.xhtml"))


class ImportTest(unittest.TestCase):
    """Ordnerbasierter Import: Kopieren, Kollisionen, Dubletten, Teilausfall."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.archive = root / "archive"
        self.archive.mkdir()
        self.source = root / "quelle"
        self.source.mkdir()
        self.lib = Library(self.archive, root / "data")

    def tearDown(self):
        self.lib.close()
        self.tmp.cleanup()

    def test_import_copies_and_leaves_source_untouched(self):
        for i, title in enumerate(("Drachenbuch", "Ritterbuch", "Seefahrtbuch"), start=1):
            make_epub(self.source / f"original{i}.epub", title=title)
        before = {p.name: p.read_bytes() for p in self.source.iterdir()}

        result = self.lib.import_books(self.source, self.lib.repo.file_hashes())

        self.assertEqual(len(result["imported"]), 3)
        self.assertEqual(result["duplicates"], [])
        self.assertEqual(result["failed"], [])
        self.assertEqual({p.name: p.read_bytes() for p in self.source.iterdir()}, before)
        self.assertEqual(
            sorted(p.name for p in self.archive.iterdir()),
            [
                "Drachenbuch - Autor, Test.epub",
                "Ritterbuch - Autor, Test.epub",
                "Seefahrtbuch - Autor, Test.epub",
            ],
        )
        self.lib.sync()
        self.assertEqual(self.lib.repo.count(), 3)

    def test_name_collision_gets_numbered(self):
        existing = self.archive / "Testbuch - Autor, Test.epub"
        make_epub(existing, title="Testbuch", description="alt")
        original = existing.read_bytes()
        make_epub(self.source / "neu.epub", title="Testbuch", description="neu")

        result = self.lib.import_books(self.source, self.lib.repo.file_hashes())

        self.assertEqual(len(result["imported"]), 1)
        self.assertEqual(result["imported"][0].name, "Testbuch - Autor, Test (2).epub")
        self.assertEqual(existing.read_bytes(), original)

    def test_duplicate_against_existing_library(self):
        make_epub(self.archive / "bestand.epub", title="Bestandsbuch")
        self.lib.sync()
        shutil.copy2(self.archive / "bestand.epub", self.source / "kopie.epub")

        result = self.lib.import_books(self.source, self.lib.repo.file_hashes())

        self.assertEqual(result["imported"], [])
        self.assertEqual(result["duplicates"], ["kopie.epub"])
        self.assertEqual(len(list(self.archive.iterdir())), 1)

    def test_duplicate_within_batch(self):
        make_epub(self.source / "a.epub", title="Doppelt")
        shutil.copy2(self.source / "a.epub", self.source / "b.epub")

        result = self.lib.import_books(self.source, self.lib.repo.file_hashes())

        self.assertEqual(len(result["imported"]), 1)
        self.assertEqual(result["duplicates"], ["b.epub"])

    def test_broken_epub_does_not_abort(self):
        make_epub(self.source / "gut.epub", title="Gutes Buch")
        (self.source / "kaputt.epub").write_bytes(b"kein epub")

        result = self.lib.import_books(self.source, self.lib.repo.file_hashes())

        self.assertEqual(len(result["imported"]), 1)
        self.assertEqual(len(result["failed"]), 1)
        self.assertEqual(result["failed"][0][0], "kaputt.epub")
        self.lib.sync()
        self.assertEqual(self.lib.repo.count(), 1)

    def test_empty_folder(self):
        result = self.lib.import_books(self.source, self.lib.repo.file_hashes())
        self.assertEqual(result, {"imported": [], "duplicates": [], "failed": [], "entries": []})

    def test_source_is_archive_skips_all(self):
        make_epub(self.archive / "da.epub", title="Schon da")
        result = self.lib.import_books(self.archive, set())
        self.assertEqual(result["imported"], [])
        self.assertEqual(result["duplicates"], ["da.epub"])

    def test_progress_callback_reports_each_file(self):
        make_epub(self.source / "a.epub", title="A")
        make_epub(self.source / "b.epub", title="B")
        (self.source / "kaputt.epub").write_bytes(b"kein epub")
        calls = []

        def on_progress(done, total, entry):
            calls.append((done, total, entry["status"]))

        result = self.lib.import_books(self.source, set(), on_progress)
        self.assertEqual(len(result["entries"]), 3)
        self.assertEqual([c[0] for c in calls], [1, 2, 3])
        self.assertTrue(all(c[1] == 3 for c in calls))
        self.assertEqual({c[2] for c in calls}, {"importiert", "fehlgeschlagen"})

    def test_entries_and_csv_contain_source_status_target_reason(self):
        make_epub(self.source / "a.epub", title="Neu")
        shutil.copy2(self.source / "a.epub", self.source / "b.epub")
        (self.source / "kaputt.epub").write_bytes(b"kein epub")
        result = self.lib.import_books(self.source, set())

        by_name = {Path(e["source"]).name: e for e in result["entries"]}
        self.assertEqual(by_name["a.epub"]["status"], "importiert")
        self.assertTrue(by_name["a.epub"]["target"])
        self.assertEqual(by_name["b.epub"]["status"], "dublette")
        self.assertIn("Dublette", by_name["b.epub"]["reason"])
        self.assertEqual(by_name["kaputt.epub"]["status"], "fehlgeschlagen")
        self.assertTrue(by_name["kaputt.epub"]["reason"])

        text = import_csv(result)
        rows = list(csv.reader(io.StringIO(text), delimiter=";"))
        self.assertEqual(rows[0], ["Quelle", "Status", "Ziel", "Grund"])
        self.assertEqual(len(rows), 4)
        self.assertIn("importiert", text)
        self.assertIn("dublette", text)
        self.assertIn("fehlgeschlagen", text)


if __name__ == "__main__":
    unittest.main()
