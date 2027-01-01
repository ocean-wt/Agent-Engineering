import unittest
from labs.process import experiment


class ProcessTests(unittest.TestCase):
    def test_memory(self):
        self.assertEqual(experiment("memory"), ("20", None))

    def test_save(self):
        self.assertEqual(experiment("save"), ("20", "20"))

    def test_fresh_directory(self):
        experiment("save")
        self.assertIsNone(experiment("memory")[1])

    def test_mode(self):
        with self.assertRaises(ValueError):
            experiment("typo")
