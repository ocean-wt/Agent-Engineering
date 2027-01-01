import unittest
from labs.loop import run


class LoopTests(unittest.TestCase):
    def test_trace(self):
        result, log = run()
        self.assertEqual(result, "done")
        self.assertEqual([r["op"] for r in log], ["read", "read", "finish"])
        self.assertEqual(log[-1]["total"], 20)

    def test_variable_input(self):
        for b in (0, 8, 13):
            status, events = run(b_pages=b)
            self.assertEqual(status, "done")
            self.assertEqual(events[-1]["total"], 12 + b)
        for bad in (True, -1, "13", None):
            self.assertEqual(run(b_pages=bad)[0], "bad_data")

    def test_bound(self):
        self.assertEqual(run(budget=0), ("limit", []))
        self.assertEqual(run(budget=2)[0], "limit")
        self.assertEqual(len(run("repeat", 5)[1]), 5)
        self.assertEqual(run("repeat")[0], "limit")

    def test_bad_results(self):
        self.assertEqual(run("dirty")[0], "bad_data")
        self.assertEqual(run("unknown")[0], "denied")
        self.assertEqual(run(policy=lambda *_: None)[0], "invalid")
        self.assertEqual(run(policy=lambda *_: {"op": "finish", "total": 20})[0],
                         "unverified")

    def test_false_total(self):
        def wrong(notes, mode):
            if len(notes) == 2:
                return {"op": "finish", "total": 21}
            return {"op": "read", "key": "BA"[len(notes)]}
        self.assertEqual(run(policy=wrong)[0], "unverified")
