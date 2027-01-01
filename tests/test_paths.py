import unittest
from pathlib import Path, PurePosixPath
from labs.paths import compare


class PathTests(unittest.TestCase):
    def test_same_name(self):
        self.assertEqual(compare(), ["12", "8"])

    def test_missing(self):
        self.assertEqual(compare(False), ["12", "missing"])

    def test_caller_directory(self):
        before = Path.cwd()
        compare()
        self.assertEqual(Path.cwd(), before)

    def test_absolute(self):
        self.assertEqual(PurePosixPath("/lab/a") / "/b", PurePosixPath("/b"))
