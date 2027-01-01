import json
import unittest
from labs.handoff import pack, resume


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.active = dict(task="T", version="v1", box="b")
        self.raw = pack(**self.active)
        self.store = {("T", "v1"): (12, 8), ("T", "v2"): (12, 13)}
        self.reply = dict(self.active, pages=20)

    def test_pinned(self):
        self.assertEqual(resume(self.raw, self.active, self.store, self.reply),
                         ("verified", 20))

    def test_lost(self):
        for key in self.active:
            plan = self.active.copy()
            del plan[key]
            self.assertEqual(resume(json.dumps(plan), self.active, self.store, self.reply),
                             ("missing " + key, None))

    def test_invalid(self):
        for text in ("[", "null", "[]"):
            self.assertEqual(resume(text, self.active, self.store, self.reply),
                             ("invalid snapshot", None))
        self.assertEqual(resume(self.raw, self.active, {}, self.reply), ("missing input", None))

    def test_scope(self):
        for key in self.active:
            changed = {**self.active, key: "other"}
            self.assertEqual(resume(self.raw, changed, self.store, self.reply),
                             ("changed " + key, None))
            self.assertEqual(resume(self.raw, self.active, self.store, changed),
                             ("receipt " + key, None))

    def test_result(self):
        for pages in (True, "20", None, 25):
            self.assertEqual(resume(self.raw, self.active, self.store,
                                    dict(self.reply, pages=pages)), ("bad result", None))
