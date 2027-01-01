import json
import unittest
from labs.history import replay


class HistoryTests(unittest.TestCase):
    def test_clean_start(self):
        self.assertEqual(replay("[]"), ("ready", 0, "send"))

    def test_pending(self):
        self.assertEqual(replay('["intent"]'), ("pending", 1, "reconcile"))
        self.assertEqual(replay('["intent","ack"]'), ("done", 1, "stop"))

        self.assertEqual(replay('["intent","found"]'), ("done", 1, "stop"))
        self.assertEqual(replay('["intent","absent"]'), ("ready", 1, "send"))

    def test_found(self):
        raw = '["intent","timeout","found"]'
        self.assertEqual(replay(raw), ("done", 1, "stop"))
        self.assertEqual(replay(raw), replay(raw))

    def test_budget(self):
        cycle = ["intent", "timeout", "absent"]
        self.assertEqual(replay(json.dumps(cycle)), ("ready", 1, "send"))
        self.assertEqual(replay(json.dumps(cycle * 2)), ("ready", 2, "review"))
        with self.assertRaisesRegex(ValueError, "budget exceeded"):
            replay(json.dumps(cycle * 2 + ["intent"]))

    def test_illegal(self):
        for raw in ('["ack"]', '["intent","timeout","intent"]',
                    '["intent","ack","intent"]', '["intent",{}]', '{}'):
            with self.assertRaises(ValueError):
                replay(raw)

    def test_limit(self):
        for limit in (0, True, -1):
            with self.assertRaisesRegex(ValueError, "limit"):
                replay("[]", limit)
