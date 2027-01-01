import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from labs.events import record


class EventTests(unittest.TestCase):
    def setUp(self):
        Path(".local/tmp").mkdir(exist_ok=True, parents=True)
        temp = TemporaryDirectory(dir=".local/tmp")
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name) / "events.sqlite"

    def test_gap(self):
        self.assertEqual(record(self.db, "x", 3, "done"), [])
        self.assertEqual(record(self.db, "x", 1, "start"), ["start"])
        self.assertEqual(record(self.db, "x", 2, "save"), ["start", "save", "done"])

    def test_duplicate(self):
        for _ in range(2):
            self.assertEqual(record(self.db, "x", 1, "start"), ["start"])

    def test_conflict(self):
        record(self.db, "x", 1, "start")
        with self.assertRaisesRegex(ValueError, "conflicting replay"):
            record(self.db, "x", 1, "change")
        self.assertEqual(record(self.db, "x", 1, "start"), ["start"])

    def test_partition(self):
        record(self.db, "x", 1, "start")
        self.assertEqual(record(self.db, "y", 2, "done"), [])

    def test_invalid(self):
        for seq in (0, -1, True, "2"):
            with self.assertRaises(ValueError):
                record(self.db, "x", seq, "start")
