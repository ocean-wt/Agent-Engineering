import unittest
from labs.receipts import verify, reconcile


class LessonTests(unittest.TestCase):
    def test_clean(self):
        raw = dict(task="d", at=95, state="saved", pages=20, note="ignored")
        self.assertEqual(verify(raw, "d", 100), ("saved", 20))
        self.assertEqual(verify(raw, "d", 101), ("stale", None))

    def test_type(self):
        for p in (True, "20", 0, -1, None):
            raw = dict(task="d", at=100, state="saved", pages=p)
            self.assertEqual(verify(raw, "d", 100), ("invalid", None))

    def test_wrong(self):
        for raw in (None, {}, dict(task="b", at=100, state="absent")):
            self.assertEqual(verify(raw, "d", 100)[0], "invalid")

    def test_future(self):
        self.assertEqual(verify(dict(task="d", at=101), "d", 100)[0], "invalid")

    def test_absent(self):
        raw = dict(task="d", at=100, state="absent")
        self.assertEqual(verify(raw, "d", 100), ("absent", None))
        raw["pages"] = 20
        self.assertEqual(verify(raw, "d", 100)[0], "invalid")

    def test_timeout(self):
        calls = []
        def slow(task):
            calls.append(task)
            raise TimeoutError
        self.assertEqual(reconcile(slow, "d", 100), ("unknown", None))
        self.assertEqual(calls, ["d"])
