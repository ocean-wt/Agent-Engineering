import unittest
from labs.tokens import budget, encode


class TokenTests(unittest.TestCase):
    def test_baseline(self):
        self.assertEqual(encode("报告A报告", False), [0, 1, 2, 0, 1])

    def test_merge(self):
        self.assertEqual(encode("报告A报告"), [3, 2, 3])
        self.assertEqual(encode("报告报告报"), [3, 3, 0])

    def test_order(self):
        self.assertEqual(encode("告报"), [1, 0])
        self.assertEqual(encode(""), [])

    def test_unknown(self):
        with self.assertRaisesRegex(ValueError, "unknown token"):
            encode("报告B")

    def test_room(self):
        self.assertEqual(budget(encode("报告A报告", False)), (3, "short"))
        self.assertEqual(budget(encode("报告A报告")), (5, "fit"))
        self.assertEqual(budget([0] * 4), (4, "fit"))
        self.assertEqual(budget([0] * 9), (-1, "short"))

    def test_invalid(self):
        for cost in (-1, True, 0.5):
            with self.assertRaises(ValueError):
                budget([], overhead=cost)
