import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from labs.checkpoint import connect, take, advance


class LessonTests(unittest.TestCase):
    def test_early(self):
        with closing(connect(":memory:")) as db:
            self.assertEqual(take(db, 0), (1, 0))
            self.assertIsNone(take(db, 9))

    def test_expired(self):
        with closing(connect(":memory:")) as db:
            self.assertFalse(advance(db, take(db, 0), 10, 5))

    def test_stale(self):
        with closing(connect(":memory:")) as db:
            old = take(db, 0)
            self.assertEqual(take(db, 10), (2, 0))
            self.assertFalse(advance(db, old, 11, 20))

    def test_replay(self):
        with closing(connect(":memory:")) as db:
            t = take(db, 0)
            self.assertTrue(advance(db, t, 1, 12))
            self.assertFalse(advance(db, t, 2, 12))
            self.assertTrue(advance(db, (1, 1), 3, 13))
            self.assertIsNone(take(db, 20))
            self.assertEqual(db.execute("SELECT pages FROM job").fetchone(), (25,))

    def test_reopen(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "job.db"
            with closing(connect(path)) as a:
                advance(a, take(a, 0), 2, 12)
            with closing(connect(path)) as b:
                t = take(b, 10)
                self.assertEqual(t, (2, 1))
                self.assertTrue(advance(b, t, 11, 8))
                self.assertEqual(b.execute("SELECT pages FROM job").fetchone(), (20,))

    def test_bad(self):
        with closing(connect(":memory:")) as db:
            with self.assertRaises(ValueError):
                advance(db, take(db, 0), 1, True)
