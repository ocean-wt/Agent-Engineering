import unittest
from labs.compression import NOTES, REQUIRED, compress, cost, recall


class CompressionTests(unittest.TestCase):
    def test_tail(self):
        kept = compress(NOTES, REQUIRED, 17, False)
        self.assertEqual(kept, list(NOTES[-3:]))
        self.assertEqual((cost(kept), recall(kept, REQUIRED)), (14, 0))

    def test_pinned(self):
        kept = compress(NOTES, REQUIRED, 17)
        self.assertEqual(kept, ["仅草稿", "保留来源", "A=12", "B=8"])
        self.assertEqual((cost(kept), recall(kept, REQUIRED)), (17, 1))

    def test_boundary(self):
        self.assertEqual(compress(NOTES, REQUIRED, 8), list(REQUIRED))
        with self.assertRaisesRegex(ValueError, "rules exceed"):
            compress(NOTES, REQUIRED, 7)

    def test_missing(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            compress(NOTES[1:], REQUIRED, 17)

    def test_recall(self):
        self.assertEqual(recall(["仅草稿"] * 2, REQUIRED), 0.5)
        with self.assertRaises(ValueError):
            recall([], [])

    def test_invalid(self):
        for value in (-1, True, 2.2):
            with self.assertRaises(ValueError):
                compress(NOTES, REQUIRED, value)
