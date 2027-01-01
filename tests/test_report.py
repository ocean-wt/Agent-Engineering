import sqlite3
import subprocess
import sys
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from report_demo import collect, draft, preview


class ReportTests(unittest.TestCase):
    def setUp(self):
        root = Path(".local/tmp")
        root.mkdir(parents=True, exist_ok=True)
        directory = TemporaryDirectory(dir=root)
        self.addCleanup(directory.cleanup)
        self.db = Path(directory.name) / "report.sqlite"

    def rows(self):
        with closing(sqlite3.connect(self.db)) as db:
            return db.execute(
                "SELECT id, phase, body FROM jobs LEFT JOIN drafts ON id=job ORDER BY id"
            ).fetchall()

    def test_input_reaches_preview(self):
        for b in (0, 5, 8, 13):
            self.assertEqual(preview(self.db, str(b), b), ("created", f"PAGES={12+b}"))
        self.assertEqual(len(self.rows()), 4)

    def test_no_write_on_bad_input(self):
        with self.assertRaisesRegex(ValueError, "limit"):
            collect(13, budget=2)
        with self.assertRaisesRegex(ValueError, "bad_data"):
            preview(self.db, "r1", "13")
        self.assertFalse(self.db.exists())

    def test_commit_then_crash(self):
        child = subprocess.run(
            [sys.executable, "-B", "-c",
             "import sys; from report_demo import draft; draft(sys.argv[1], 'r1', 13, 'after')",
             str(self.db)], timeout=10)
        self.assertEqual(child.returncode, 22)
        self.assertEqual(self.rows(), [("r1", "done", "pages=25")])
        self.assertEqual(preview(self.db, "r1", 13), ("reused", "PAGES=25"))

    def test_reject_changed_input_and_mismatched_draft(self):
        draft(self.db, "r1", 13)
        with self.assertRaisesRegex(ValueError, "changed input"):
            draft(self.db, "r1", 8)
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("UPDATE drafts SET body='pages=99' WHERE job='r1'")
            db.commit()
        with self.assertRaisesRegex(ValueError, "inconsistent draft"):
            preview(self.db, "r1", 13)

    def test_retry_preview_preserves_one_draft(self):
        for mode, message in [("slow", "created, preview=timeout"),
                              ("fail", "reused, preview=exit=7")]:
            with self.assertRaisesRegex(RuntimeError, message):
                preview(self.db, "r9", 5, mode)
        self.assertEqual(preview(self.db, "r9", 5), ("reused", "PAGES=17"))
        self.assertEqual(self.rows(), [("r9", "done", "pages=17")])
