import os
import unittest
from labs.contexts import inspect, open_page, workspace


@unittest.skipUnless(os.getenv("PA_BROWSER_TESTS") == "1", "opt-in local Edge lab")
class ContextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        api = sync_playwright().start()
        cls.addClassCleanup(api.stop)
        cls.browser = api.chromium.launch(channel="msedge")
        cls.addClassCleanup(cls.browser.close)

    def tearDown(self):
        self.assertEqual(self.browser.contexts, [])

    def test_partition(self):
        self.assertEqual(inspect(self.browser), ("pages=25", None))

    def test_same_origin(self):
        with workspace(self.browser) as ctx:
            page = open_page(ctx)
            self.assertEqual(page.title(), "Demo")
            self.assertEqual(page.url, "https://lesson.invalid/")

    def test_close_on_error(self):
        with self.assertRaisesRegex(RuntimeError, "cancel"):
            with workspace(self.browser) as ctx:
                page = open_page(ctx)
                raise RuntimeError("cancel")
        self.assertTrue(page.is_closed())

    def test_fresh_context(self):
        with workspace(self.browser) as ctx:
            open_page(ctx).evaluate("localStorage.setItem('draft', 'old')")
        with workspace(self.browser) as ctx:
            self.assertIsNone(open_page(ctx).evaluate("localStorage.getItem('draft')"))

    def test_close_tab_only(self):
        with workspace(self.browser) as ctx:
            page = open_page(ctx)
            page.evaluate("localStorage.setItem('draft', 'kept')")
            page.close()
            self.assertEqual(open_page(ctx).evaluate("localStorage.getItem('draft')"), "kept")
