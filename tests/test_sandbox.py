import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from labs.sandbox import render


class SandboxTests(unittest.TestCase):
    def setUp(self):
        root = Path(".local/tmp")
        root.mkdir(parents=True, exist_ok=True)
        folder = TemporaryDirectory(dir=root)
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def tearDown(self):
        self.assertEqual(list(self.root.iterdir()), [])

    def test_normal(self):
        self.assertEqual(render(root=self.root), "PAGES=20")

    def test_input_is_per_job(self):
        for text in ("pages=25", "pages=12", "pages=25"):
            self.assertEqual(render(root=self.root, text=text), text.upper())

    def test_failure(self):
        self.assertEqual(render("fail", self.root), "exit=7")

    def test_timeout(self):
        self.assertEqual(render("slow", self.root, timeout=0.4), "timeout")

    def test_unknown(self):
        with self.assertRaises(ValueError):
            render("other", self.root)
