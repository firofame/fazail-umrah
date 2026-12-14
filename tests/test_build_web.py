"""Tests for the static viewer generator (no network, no browser)."""
import json
import re
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import build_web  # noqa: E402


def extract_embedded(html):
    match = re.search(
        r'<script type="application/json" id="hadithData">(.*?)</script>', html, re.S
    )
    assert match, "embedded dataset not found"
    return json.loads(match.group(1))


class BuildWebTests(unittest.TestCase):
    def test_committed_index_is_up_to_date(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "index.html"
            build_web.build(ROOT, out)
            expected = out.read_text(encoding="utf-8")
        actual = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertEqual(actual, expected, "index.html is stale: run python3 build_web.py")

    def test_embedded_dataset_round_trips(self):
        hadiths = json.loads((ROOT / "data/fazail_umrah.json").read_text(encoding="utf-8"))
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertEqual(extract_embedded(html), hadiths)

    def test_hostile_text_cannot_break_out_of_script(self):
        record = {
            "id": "x:1",
            "category": "c",
            "collection": "k",
            "english_text": "</script><script>alert(1)</script> &  ",
        }
        html = build_web.render([record])
        self.assertEqual(html.lower().count("<script>alert"), 0)
        self.assertEqual(extract_embedded(html), [record])

    def test_template_tokens_in_data_are_left_alone(self):
        record = {
            "id": "x:1",
            "category": "c",
            "collection": "k",
            "english_text": "@@AUDIO_SECTION@@ @@TOTAL@@",
        }
        html = build_web.render([record], "<section>audio</section>")
        self.assertEqual(extract_embedded(html), [record])

    def test_no_unreplaced_tokens(self):
        html = build_web.render([{"id": "x:1", "category": "c", "collection": "k"}])
        self.assertNotIn("@@", html)

    def test_counts_rendered(self):
        records = [
            {"id": "a:1", "category": "c1", "collection": "k1"},
            {"id": "a:2", "category": "c2", "collection": "k1"},
        ]
        html = build_web.render(records)
        self.assertIn('id="totalCount">2<', html)


if __name__ == "__main__":
    unittest.main()
