import shutil
import unittest
from pathlib import Path
from labs.versions import demo


@unittest.skipUnless(shutil.which("git"), "requires Git 2.28+")
class VersionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = Path.cwd()
        cls.notes = demo()

    def test_base(self):
        self.assertEqual(self.notes["main"], "base")

    def test_branches(self):
        self.assertEqual(self.notes["engine"], "read")
        self.assertEqual(self.notes["platform"], "save")

    def test_caller(self):
        self.assertEqual(Path.cwd(), self.before)
