import asyncio
import unittest
from labs.concurrency import cancel_one, run


class ConcurrencyTests(unittest.TestCase):
    def test_serial(self):
        result, events, _ = asyncio.run(run({"A": 0, "B": 0}, False))
        self.assertEqual(result, ["A", "B"])
        self.assertLess(events.index(("cleanup", "A")), events.index(("start", "B")))

    def test_overlap(self):
        result, events, _ = asyncio.run(run({"A": 0, "B": 0, "C": 0}))
        self.assertEqual(result, ["A", "B", "C"])
        self.assertEqual({name for op, name in events[:3] if op == "start"}, set(result))
        for key in result:
            self.assertEqual(events.count(("cleanup", key)), 1)

    def test_results_preserve_submission_order(self):
        result, events, _ = asyncio.run(run({"B": .02, "A": 0}))
        self.assertEqual(result, ["B", "A"])
        self.assertIn(("done", "A"), events)

    def test_cancel(self):
        self.assertEqual(asyncio.run(cancel_one()), [
            ("start", "A"), ("cancel", "A"), ("cleanup", "A"), ("joined", "A")])

    def test_empty(self):
        result, events, seconds = asyncio.run(run({}))
        self.assertEqual((result, events), ([], []))
        self.assertGreaterEqual(seconds, 0)
