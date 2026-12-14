"""Integrity checks for the published dataset files (read-only; no network)."""
import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

REQUIRED_FIELDS = {
    "id", "collection", "reference", "in_book_reference", "category",
    "category_arabic", "book_english", "book_arabic", "chapter_english",
    "chapter_arabic", "grade", "english_text", "arabic_text", "sunnah_url",
}
NON_EMPTY_FIELDS = (
    "id", "collection", "reference", "category", "category_arabic",
    "english_text", "arabic_text", "sunnah_url",
)
# Records citing secondary compilations that have no direct Sunnah.com page.
# They point at the Sunnah.com root. New records must not be added here
# without a documented reason.
SECONDARY_SOURCE_IDS = {
    "sahih-targhib:1114",
    "tabarani:1112",
    "tabarani:7473",
    "ahmad:23000",
}
ARABIC_LETTER = re.compile(r"[ء-ي]")
ID_PATTERN = re.compile(r"^[a-z][a-z0-9-]*:[0-9]+[a-z]?$")


def load_json():
    return json.loads((DATA / "fazail_umrah.json").read_text(encoding="utf-8"))


class DatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hadiths = load_json()

    def test_is_non_empty_list_of_objects(self):
        self.assertIsInstance(self.hadiths, list)
        self.assertGreater(len(self.hadiths), 0)
        for h in self.hadiths:
            self.assertIsInstance(h, dict)

    def test_schema(self):
        for h in self.hadiths:
            with self.subTest(id=h.get("id")):
                self.assertEqual(set(h), REQUIRED_FIELDS)
                for key, value in h.items():
                    self.assertIsInstance(value, str, key)
                for key in NON_EMPTY_FIELDS:
                    self.assertTrue(h[key].strip(), f"{key} is empty")

    def test_ids_are_unique_and_well_formed(self):
        ids = [h["id"] for h in self.hadiths]
        self.assertEqual(len(ids), len(set(ids)), "duplicate ids")
        for i in ids:
            self.assertRegex(i, ID_PATTERN)

    def test_sunnah_urls_match_ids(self):
        for h in self.hadiths:
            with self.subTest(id=h["id"]):
                if h["id"] in SECONDARY_SOURCE_IDS:
                    self.assertEqual(h["sunnah_url"].rstrip("/"), "https://sunnah.com")
                else:
                    self.assertEqual(h["sunnah_url"], f"https://sunnah.com/{h['id']}")

    def test_secondary_source_allowlist_is_current(self):
        ids = {h["id"] for h in self.hadiths}
        self.assertLessEqual(SECONDARY_SOURCE_IDS, ids)

    def test_arabic_text_is_arabic(self):
        for h in self.hadiths:
            with self.subTest(id=h["id"]):
                self.assertRegex(h["arabic_text"], ARABIC_LETTER)
                self.assertRegex(h["category_arabic"], ARABIC_LETTER)

    def test_no_markup_in_text_fields(self):
        for h in self.hadiths:
            for key, value in h.items():
                with self.subTest(id=h["id"], field=key):
                    self.assertNotRegex(value, r"<\s*/?\s*[A-Za-z!]")

    def test_category_arabic_is_consistent(self):
        mapping = {}
        for h in self.hadiths:
            mapping.setdefault(h["category"], set()).add(h["category_arabic"])
        for category, arabic in mapping.items():
            with self.subTest(category=category):
                self.assertEqual(len(arabic), 1)

    def test_csv_mirrors_json(self):
        with (DATA / "fazail_umrah.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([r["id"] for r in rows], [h["id"] for h in self.hadiths])
        by_id = {h["id"]: h for h in self.hadiths}
        for row in rows:
            for key, value in row.items():
                with self.subTest(id=row["id"], field=key):
                    self.assertIn(key, REQUIRED_FIELDS)
                    self.assertEqual(value, by_id[row["id"]][key])

    def test_markdown_compendium_references_every_record(self):
        md = (DATA / "FAZAIL_OF_UMRAH.md").read_text(encoding="utf-8")
        for h in self.hadiths:
            with self.subTest(id=h["id"]):
                self.assertIn(h["reference"], md)


if __name__ == "__main__":
    unittest.main()
