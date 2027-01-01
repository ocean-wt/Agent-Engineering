import unittest
from labs.pool import Pool


class PoolTests(unittest.TestCase):
    def test_warm_cold(self):
        pool = Pool(1)
        with pool.acquire("A") as (a, mode, ms):
            self.assertEqual((mode, ms), ("warm", 30))
            a["draft"] = "first"
        self.assertEqual(a, {})
        with pool.acquire("B") as (b, mode, ms):
            self.assertEqual((mode, ms), ("cold", 230))
            self.assertEqual(b, {"tool": "v1", "tenant": "B"})
            self.assertIsNot(a, b)

    def test_isolated(self):
        pool = Pool(2)
        with pool.acquire("A") as (a, _, _), pool.acquire("B") as (b, _, _):
            a["draft"] = "first"
            self.assertNotIn("draft", b)
            self.assertEqual(b["tenant"], "B")

    def test_exception(self):
        pool = Pool(1)
        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            with pool.acquire("A") as (a, _, _):
                a["draft"] = "first"
                raise RuntimeError("interrupted")
        self.assertEqual(a, {})
        self.assertEqual(pool.idle, [])

    def test_dirty(self):
        pool = Pool(1)
        pool.idle[0]["draft"] = "old"
        with self.assertRaisesRegex(RuntimeError, "discarded"):
            with pool.acquire("B"):
                self.fail("unexpected assignment")
        self.assertEqual(pool.idle, [])

    def test_version(self):
        pool = Pool(1)
        pool.idle[0]["tool"] = "v0"
        with self.assertRaises(RuntimeError):
            with pool.acquire("A"):
                self.fail("stale tool")

    def test_invalid(self):
        for n in (-1, True, 1.5):
            with self.assertRaises(ValueError):
                Pool(n)
        pool = Pool(1)
        with self.assertRaises(ValueError):
            with pool.acquire(" "):
                self.fail("missing tenant")
        self.assertEqual(len(pool.idle), 1)
