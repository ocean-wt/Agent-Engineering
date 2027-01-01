import unittest
from labs.boot import Plan, timeline, admit


class BootTests(unittest.TestCase):
    def test_serial(self):
        spans = timeline(Plan(), False)
        self.assertEqual(spans["network"], (110, 160))
        self.assertEqual(spans["probe"], (260, 280))

    def test_parallel(self):
        spans = timeline(Plan())
        self.assertEqual(spans["network"], (30, 80))
        self.assertEqual(spans["vmm"], (110, 150))
        self.assertEqual(spans["probe"], (210, 230))

    def test_bottleneck(self):
        self.assertEqual(timeline(Plan(network=10))["probe"][1], 230)
        self.assertEqual(timeline(Plan(disk=20))["probe"][1], 200)
        self.assertEqual(timeline(Plan(network=110))["probe"][1], 260)

    def test_health(self):
        trace = timeline(Plan())
        self.assertEqual(admit(trace, 230, True), "assign")
        self.assertEqual(admit(trace, 229, True), "late")
        self.assertEqual(admit(trace, 250, False), "hold")

    def test_invalid(self):
        for value in (-1, True, 2.5):
            with self.assertRaisesRegex(ValueError, "guest"):
                timeline(Plan(guest=value))

    def test_queue(self):
        self.assertEqual(timeline(Plan(queue=0))["probe"][1], 200)
