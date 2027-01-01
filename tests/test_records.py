import unittest
from labs.records import pages, total


class RecordTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(total([("B", "8"), ("A", 12)]), 20)
        self.assertEqual(total([("A", "0"), ("B", 0)]), 0)

    def test_invalid(self):
        for x in [True, False, "", "-1", -1, " 8", "８", 8.0, None]:
            with self.subTest(x=x), self.assertRaises(ValueError):
                pages(x)

    def test_missing(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            total([("A", 12)])

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            total([("B", 8), ("B", 8)])

    def test_unknown(self):
        with self.assertRaisesRegex(ValueError, "unknown"):
            total([("A", 12), ("C", 8)])
