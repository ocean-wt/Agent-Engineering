import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import closing
from labs.transactions import setup, save, counts


class TransactionTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        setup(self.db)

    def test_repeat(self):
        self.assertEqual(save(self.db, "T", 20), "created")
        self.assertEqual(save(self.db, "T", 20), "reused")
        self.assertEqual(counts(self.db), (1, 1))

    def test_conflict(self):
        save(self.db, "T", 20)
        with self.assertRaisesRegex(ValueError, "conflict"):
            save(self.db, "T", 25)
        self.assertEqual(save(self.db, "T", 20), "reused")

    def test_rollback(self):
        save(self.db, "U", 10)
        with self.assertRaises(RuntimeError):
            save(self.db, "T", 20, fail=True)
        self.assertEqual(counts(self.db), (1, 1))
        self.assertEqual(save(self.db, "T", 20), "created")

    def test_constraint(self):
        save(self.db, "T", 20)
        with self.assertRaises(sqlite3.IntegrityError), self.db:
            self.db.execute("INSERT INTO drafts VALUES (?, ?)", ("T", 20))
        self.assertEqual(counts(self.db), (1, 1))

    def test_invalid(self):
        for pages in (True, 0, "12"):
            with self.assertRaises(ValueError):
                save(self.db, "T", pages)
        self.assertEqual(counts(self.db), (0, 0))

    def test_reopen(self):
        root = Path(".local/tmp")
        root.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=root) as directory:
            path = Path(directory) / "draft.sqlite"
            with closing(sqlite3.connect(path)) as db:
                setup(db)
                save(db, "T", 25)
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(save(db, "T", 25), "reused")
                self.assertEqual(counts(db), (1, 1))
