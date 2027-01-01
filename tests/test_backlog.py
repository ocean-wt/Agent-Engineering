import unittest
from labs.backlog import dispatch


class BacklogTests(unittest.TestCase):
    def test_order(self):
        self.assertEqual(dispatch(["B", "A"])[1], [("done", "B"), ("done", "A")])

    def test_duplicate(self):
        done, log = dispatch(["A"] * 4)
        self.assertEqual(done, {"A"})
        self.assertEqual(log.count(("duplicate", "A")), 3)
        self.assertEqual(log.count(("done", "A")), 1)

    def test_retry_tail(self):
        _, log = dispatch(["A", "B", "A"], ["A"])
        self.assertEqual(log, [("duplicate", "A"), ("retry", "A"),
                               ("done", "B"), ("done", "A")])

    def test_bound(self):
        done, log = dispatch(["C", "B", "A"], ["C", "A", "B"])
        self.assertEqual(len(log), 6)
        self.assertEqual(len(done), 3)

    def test_invalid(self):
        self.assertEqual(dispatch([]), (set(), []))
        for key in ("", "  ", None, 1):
            with self.assertRaises(ValueError):
                dispatch(["A", key])
