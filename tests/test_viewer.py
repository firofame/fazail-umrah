"""Browser tests for index.html (skipped when Playwright is not installed).

Install with:  pip install playwright && python -m playwright install chromium
External requests (Tailwind CDN, fonts) are blocked so the tests run offline
and exercise only the viewer's own logic.
"""
import json
import unittest
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None

ROOT = Path(__file__).resolve().parents[1]
INDEX_URL = (ROOT / "index.html").as_uri()
HADITHS = json.loads((ROOT / "data/fazail_umrah.json").read_text(encoding="utf-8"))


@unittest.skipIf(sync_playwright is None, "playwright not installed")
class ViewerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._pw = sync_playwright().start()
        cls.browser = cls._pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls._pw.stop()

    def setUp(self):
        self.context = self.browser.new_context()
        self.context.route(
            lambda url: not url.startswith("file:"), lambda route: route.abort()
        )
        self.page = self.context.new_page()
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))

    def tearDown(self):
        self.context.close()
        self.assertEqual(self.errors, [])

    def open(self, query=""):
        self.page.goto(INDEX_URL + query)
        self.page.wait_for_selector("#hadithsList article")

    def cards(self):
        return self.page.locator("#hadithsList article")

    def search(self, text):
        self.page.fill("#searchInput", text)
        self.page.wait_for_function(
            "q => new URLSearchParams(location.search).get('q') === (q || null)",
            arg=text.strip(),
        )

    def test_renders_all_records(self):
        self.open()
        self.assertEqual(self.cards().count(), len(HADITHS))
        self.assertEqual(
            self.page.text_content("#resultsStatus"),
            f"Showing {len(HADITHS)} of {len(HADITHS)} ahadith",
        )

    def test_arabic_search_ignores_diacritics(self):
        self.open()
        # Stored text is vowelled: "الْعُمْرَةُ إِلَى الْعُمْرَةِ كَفَّارَةٌ"
        self.search("كفارة لما بينهما")
        ids = self.cards().evaluate_all("els => els.map(e => e.id)")
        self.assertIn("h-bukhari-1773", ids)
        self.assertLess(len(ids), len(HADITHS))
        self.assertGreater(self.page.locator("#h-bukhari-1773 mark.hl").count(), 0)

    def test_english_search_is_multi_term_and_apostrophe_insensitive(self):
        self.open()
        self.search("umrah ramadan")
        n = self.cards().count()
        self.assertGreater(n, 0)
        for text in self.cards().all_text_contents():
            low = text.lower().replace("`", "").replace("'", "")
            self.assertIn("ramadan", low)

    def test_empty_state_and_reset(self):
        self.open()
        self.search("zzzzqqqq-no-match")
        self.assertEqual(self.cards().count(), 0)
        self.assertFalse(self.page.locator("#emptyState").evaluate("e => e.classList.contains('hidden')"))
        self.page.click("#emptyResetBtn")
        self.assertEqual(self.cards().count(), len(HADITHS))
        self.assertEqual(self.page.input_value("#searchInput"), "")

    def test_category_filter_updates_url_and_aria(self):
        self.open()
        category = HADITHS[0]["category"]
        expected = sum(h["category"] == category for h in HADITHS)
        pill = self.page.locator(f'.cat-btn[data-category="{category}"]')
        pill.click()
        self.assertEqual(self.cards().count(), expected)
        self.assertEqual(pill.get_attribute("aria-pressed"), "true")
        self.assertIn("cat=", self.page.url)
        self.assertFalse(self.page.locator("#resetFiltersBtn").evaluate("e => e.classList.contains('hidden')"))

    def test_url_state_is_restored(self):
        collection = HADITHS[0]["collection"]
        from urllib.parse import urlencode
        self.open("?" + urlencode({"col": collection, "q": "Paradise"}))
        self.assertEqual(self.page.input_value("#collectionFilter"), collection)
        self.assertEqual(self.page.input_value("#searchInput"), "Paradise")
        for c in self.cards().locator("span.rounded-full").all_text_contents():
            self.assertEqual(c.strip(), collection)

    def test_bookmark_persists_and_keeps_focus(self):
        self.open()
        btn = self.page.locator('#h-bukhari-1773 [data-action="bookmark"]')
        btn.click()
        self.assertEqual(self.page.text_content("#bookmarkCount"), "1")
        self.assertEqual(
            self.page.evaluate("document.activeElement.dataset.id"), "bukhari:1773"
        )
        self.page.click("#bookmarksOnlyBtn")
        self.assertEqual(self.cards().count(), 1)
        self.page.reload()
        self.page.wait_for_selector("#hadithsList article")
        self.assertEqual(self.cards().count(), 1)  # saved=1 kept in URL
        self.assertEqual(
            self.page.locator('#h-bukhari-1773 [data-action="bookmark"]').get_attribute("aria-pressed"),
            "true",
        )

    def test_secondary_records_do_not_link_to_site_root(self):
        self.open()
        for h in HADITHS:
            if h["sunnah_url"].rstrip("/") == "https://sunnah.com":
                card_id = "h-" + h["id"].replace(":", "-")
                self.assertEqual(
                    self.page.locator(f"#{card_id} a[href^='https://sunnah.com']").count(), 0
                )

    def test_slash_focuses_search_and_escape_clears(self):
        self.open()
        self.page.keyboard.press("/")
        self.assertEqual(self.page.evaluate("document.activeElement.id"), "searchInput")
        self.page.keyboard.type("zamzam")
        self.page.wait_for_function("new URLSearchParams(location.search).get('q') === 'zamzam'")
        self.page.keyboard.press("Escape")
        self.assertEqual(self.page.input_value("#searchInput"), "")
        self.assertEqual(self.cards().count(), len(HADITHS))

    def test_theme_toggle_persists(self):
        self.open()
        self.page.set_viewport_size({"width": 1280, "height": 800})
        self.page.click("#desktopThemeToggle")
        self.assertTrue(self.page.evaluate("document.documentElement.classList.contains('light')"))
        self.assertEqual(self.page.get_attribute("#desktopThemeToggle", "aria-label"), "Switch to dark theme")
        self.page.reload()
        self.assertTrue(self.page.evaluate("document.documentElement.classList.contains('light')"))

    def test_hash_link_reveals_filtered_out_record(self):
        target = HADITHS[-1]
        anchor = "h-" + target["id"].replace(":", "-")
        self.open(f"?q=zzzzqqqq#{anchor}")
        self.assertEqual(self.page.locator(f"#{anchor}").count(), 1)

    def test_highlight_inside_expanded_character_is_not_empty(self):
        # "ﷺ" folds to "صلى الله عليه وسلم"; a match ending inside that
        # expansion must still highlight the source character.
        self.open()
        self.search("صلى")
        self.assertGreater(self.page.locator("mark.hl").count(), 0)
        empty = self.page.evaluate(
            "[...document.querySelectorAll('mark.hl')].filter(m => !m.textContent).length"
        )
        self.assertEqual(empty, 0)

    def test_malformed_hash_does_not_throw(self):
        self.open("#h-%E0")  # tearDown asserts no page errors
        self.assertEqual(self.cards().count(), len(HADITHS))

    def test_icon_buttons_have_accessible_names(self):
        self.open()
        unnamed = self.page.evaluate(
            """() => [...document.querySelectorAll('button')].filter(b =>
                 !(b.getAttribute('aria-label') || b.textContent.trim())).length"""
        )
        self.assertEqual(unnamed, 0)
        for el in ("#searchInput", "#collectionFilter"):
            self.assertEqual(self.page.locator(f"label[for='{el[1:]}']").count(), 1)


if __name__ == "__main__":
    unittest.main()
