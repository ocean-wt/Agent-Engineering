import sqlite3
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from labs.recovery import save


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        root = Path(".local/tmp")
        root.mkdir(parents=True, exist_ok=True)
        folder = TemporaryDirectory(dir=root)
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "demo.sqlite"

    def crash(self, where, code):
        p = subprocess.run([sys.executable, "labs/recovery.py", where,
                            "--db", str(self.path)], timeout=10)
        self.assertEqual(p.returncode, code)

    def state(self):
        db = sqlite3.connect(self.path)
        try:
            return db.execute("SELECT phase, (SELECT count(*) FROM drafts) FROM jobs").fetchone()
        finally:
            db.close()

    def test_before_commit(self):
        self.crash("before", 21)
        self.assertEqual(self.state(), ("ready", 0))
        self.assertEqual(save(self.path), ("created", "pages=20"))
        self.assertEqual(self.state(), ("done", 1))

    def test_lost_reply(self):
        self.crash("after", 22)
        self.assertEqual(self.state(), ("done", 1))
        self.assertEqual(save(self.path), ("reused", "pages=20"))
        self.assertEqual(self.state(), ("done", 1))

    def test_change(self):
        save(self.path)
        with self.assertRaises(ValueError):
            save(self.path, pages=21)
        self.assertEqual(save(self.path, task="other", pages=21)[0], "created")

    def test_task_versions(self):
        self.assertEqual(save(self.path, task="r1", pages=25), ("created", "pages=25"))
        self.assertEqual(save(self.path, task="r2", pages=20), ("created", "pages=20"))
        with self.assertRaisesRegex(ValueError, "changed input"):
            save(self.path, task="r1", pages=20)
        self.assertEqual(save(self.path, task="r1", pages=25), ("reused", "pages=25"))

    def test_concurrent(self):
        cmd = [sys.executable, "labs/recovery.py", "--db", str(self.path)]
        children = [subprocess.Popen(cmd, stdout=subprocess.PIPE) for _ in range(2)]
        results = [p.communicate(timeout=10)[0].split()[0] for p in children]
        self.assertCountEqual(results, [b"created", b"reused"])
        self.assertEqual(self.state(), ("done", 1))
