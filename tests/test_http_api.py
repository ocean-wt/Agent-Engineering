import unittest
from labs.http_api import experiment


class ApiTests(unittest.TestCase):
    def test_normal(self):
        self.assertEqual(experiment("normal"), (201, 1))

    def test_before(self):
        self.assertEqual(experiment("before"), ("closed", 0))

    def test_after(self):
        self.assertEqual(experiment("after"), ("closed", 1))

    def test_delayed(self):
        self.assertEqual(experiment("delay"), ("timeout", 1))

    def test_independent(self):
        experiment("normal")
        self.assertEqual(experiment("before"), ("closed", 0))
