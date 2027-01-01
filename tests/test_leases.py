import unittest
from labs.leases import Job


class LeaseTests(unittest.TestCase):
    def test_boundary(self):
        j = Job()
        a = j.claim("a", 0)
        with self.assertRaises(RuntimeError):
            j.claim("b", 4)
        self.assertFalse(j.finish(a, 5, "late"))
        b = j.claim("b", 5)
        self.assertFalse(j.finish(a, 6, "old"))
        self.assertTrue(j.finish(b, 7, "new"))
        self.assertFalse(j.finish(b, 8, "again"))
        self.assertEqual(j.result, "new")

    def test_same_worker_new_epoch(self):
        j = Job()
        first = j.claim("a", 0)
        second = j.claim("a", 5)
        self.assertNotEqual(first, second)
        self.assertFalse(j.renew(first, 6))
        self.assertTrue(j.finish(second, 6, "ok"))

    def test_renew(self):
        j = Job()
        a = j.claim("a", 0)
        self.assertTrue(j.renew(a, 3))
        self.assertEqual(j.until, 8)
        self.assertFalse(j.renew(a, 8))

    def test_cancel(self):
        j = Job()
        ticket = j.claim("a", 0)
        j.cancel()
        self.assertFalse(j.renew(ticket, 1))
        self.assertFalse(j.finish(ticket, 1, "old"))
        with self.assertRaises(RuntimeError):
            j.claim("b", 5)
        self.assertIsNone(j.result)

    def test_terminal_and_bad_lease(self):
        j = Job()
        with self.assertRaises(ValueError):
            j.claim("a", 0, ttl=0)
        self.assertTrue(j.finish(j.claim("a", 1), 2, "done"))
        j.cancel()
        self.assertEqual(j.state, "done")
        with self.assertRaises(RuntimeError):
            j.claim("b", 9)
