import unittest
from labs.retry import query, p95


class LessonTests(unittest.TestCase):
    def test_deadline(self):
        events = iter([(200, 55), (200, 25)])
        self.assertEqual(query(events, 60), ("deadline", 60, [(1, "timeout", 40), (2, "timeout", 60)]))

    def test_exact(self):
        self.assertEqual(query(iter([(200, 55), (200, 25)]), 75)[:2], ("ok", 75))

    def test_throttle(self):
        events = iter([(429, 5), (200, 2)])
        self.assertEqual(query(events, 35)[0], "deadline")
        self.assertEqual(next(events), (200, 2))

    def test_stop(self):
        self.assertEqual(query(iter([(400, 10)]), 80)[0], "stop")

    def test_cap(self):
        state, ms, log = query(iter([(503, 10)] * 4), 200)
        self.assertEqual((state, ms, len(log)), ("limit", 60, 3))

    def test_tail(self):
        self.assertEqual(p95([70, 60] + [10] * 18), 60)
        with self.assertRaises(ValueError):
            p95([])
