import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import scrape


def record(record_id, text="text"):
    return {
        "id": record_id, "collection": "c", "reference": record_id,
        "in_book_reference": "", "category": "cat", "category_arabic": "ع",
        "book_english": "", "book_arabic": "", "chapter_english": "",
        "chapter_arabic": "", "grade": "", "english_text": text,
        "arabic_text": "عربي", "sunnah_url": f"https://sunnah.com/{record_id}",
    }


ENTRIES = [
    {"category": "cat", "category_arabic": "ع", "url_path": "/a:1"},
    {"category": "cat", "category_arabic": "ع", "url_path": "/b:2"},
]


class ScrapeTests(unittest.TestCase):
    def run_main(self, tmp, parse):
        with patch.object(scrape, "HADITH_ENTRIES", ENTRIES), \
                patch.object(scrape, "parse_hadith_page", side_effect=parse), \
                patch.object(scrape.time, "sleep"):
            scrape.main(tmp)

    def test_fetch_html_raises_on_curl_failure(self):
        failed = subprocess.CompletedProcess([], 22, "", "HTTP 503")
        with patch.object(scrape.subprocess, "run", return_value=failed) as run:
            with self.assertRaises(RuntimeError):
                scrape.fetch_html("/a:1")
        self.assertIn("-fsS", run.call_args.args[0])

    def test_failed_fetch_leaves_dataset_untouched(self):
        with TemporaryDirectory() as tmp:
            data = Path(tmp) / "data"
            data.mkdir()
            json_path = data / "fazail_umrah.json"
            json_path.write_text(json.dumps([record("a:1", "old")]))

            def parse(path, *_):
                if path == "/b:2":
                    raise RuntimeError("network down")
                return record(path.strip("/"), "new")

            with self.assertRaises(SystemExit):
                self.run_main(tmp, parse)
            self.assertEqual(json.loads(json_path.read_text())[0]["english_text"], "old")
            self.assertFalse((data / "fazail_umrah.csv").exists())

    def test_merge_keeps_records_not_scraped(self):
        with TemporaryDirectory() as tmp:
            data = Path(tmp) / "data"
            data.mkdir()
            json_path = data / "fazail_umrah.json"
            json_path.write_text(json.dumps(
                [record("a:1", "old"), record("extra:9", "manual")]
            ))
            self.run_main(tmp, lambda path, *_: record(path.strip("/"), "new"))
            merged = json.loads(json_path.read_text())
            self.assertEqual([r["id"] for r in merged], ["a:1", "extra:9", "b:2"])
            self.assertEqual(merged[0]["english_text"], "new")
            self.assertEqual(merged[1]["english_text"], "manual")


if __name__ == "__main__":
    unittest.main()
