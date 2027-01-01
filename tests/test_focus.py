import unittest
from dataclasses import replace
from labs.focus import View, decide


class FocusTests(unittest.TestCase):
    view = View("lab", 1, "notes", "native", "draft", 2, "title")

    def run_case(self, **changes):
        return decide(self.view, replace(self.view, **changes), 3, 5, True)

    def test_expected(self):
        self.assertEqual(self.run_case(), "would type")
        self.assertEqual(decide(self.view, self.view, 3, 5), "pause: approval")
        self.assertEqual(decide(self.view, self.view, 3, 5, "true"), "pause: approval")

    def test_device_lease(self):
        self.assertEqual(decide(self.view, self.view, 5, 5, True), "pause: expired")
        self.assertEqual(self.run_case(generation=2), "pause: device")
        self.assertEqual(self.run_case(device="other"), "pause: device")

    def test_app(self):
        self.assertEqual(self.run_case(app="messages"), "pause: app")
        self.assertEqual(self.run_case(context="webview"), "pause: app")

    def test_window(self):
        self.assertEqual(self.run_case(window="popup"), "pause: window")
        self.assertEqual(self.run_case(revision=3), "pause: window")

    def test_focus(self):
        self.assertEqual(self.run_case(focus="body"), "pause: focus")
        empty = replace(self.view, focus="")
        self.assertEqual(decide(empty, empty, 1, 5, True), "pause: focus")
