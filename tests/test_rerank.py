import unittest
from labs.rerank import cite, fuse, RANKS


class LessonTests(unittest.TestCase):
    def test_rank(self):
        order, scores = fuse(RANKS)
        self.assertEqual(order, ["A1", "A2", "B1"])
        self.assertAlmostEqual(scores["A2"], 7 / 12)

    def test_small(self):
        self.assertIsNone(cite(10, 1)[1])

    def test_boundary(self):
        self.assertEqual(cite(9, 2)[1], ("A1", 12))
        self.assertEqual(cite(10, 2), (["A2", "A1"], ("A2", 20)))

    def test_expiry(self):
        self.assertIsNone(cite(30, 3)[1])

    def test_topic(self):
        self.assertIsNone(cite(12, 1, [["B1"]])[1])

    def test_malformed(self):
        with self.assertRaises(ValueError):
            fuse([["A2", "A2"]])
        with self.assertRaises(ValueError):
            cite(10, 0)
