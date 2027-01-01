import unittest
from labs.scheduler import schedule


class SchedulerTests(unittest.TestCase):
    jobs = [("A", 8), ("B", 6), ("C", 1), ("D", 1)]

    def test_fifo(self):
        self.assertEqual(schedule(self.jobs), [
            ("A", 0, 0, 8), ("B", 1, 0, 6), ("C", 1, 6, 7), ("D", 1, 7, 8)])

    def test_short_first(self):
        rows = schedule(self.jobs, policy="short")
        self.assertEqual([r[0] for r in rows], ["C", "D", "B", "A"])
        self.assertEqual(max(r[3] for r in rows), 9)
        self.assertEqual(self.jobs[0], ("A", 8))

    def test_worker_limit(self):
        for slots in (1, 2, 5):
            rows = schedule(self.jobs, slots=slots)
            for t in range(17):
                self.assertLessEqual(sum(a <= t < b for _, _, a, b in rows), slots)
            for name, worker, start, end in rows:
                self.assertLess(worker, slots)
                self.assertEqual(end - start, dict(self.jobs)[name])

    def test_empty_and_invalid_jobs(self):
        self.assertEqual(schedule([]), [])
        for jobs in [[("A", 0)], [("A", True)], [("A", 1), ("A", 2)]]:
            with self.assertRaises(ValueError):
                schedule(jobs)

    def test_configuration(self):
        for bad in (0, -1, True):
            with self.assertRaises(ValueError):
                schedule([], slots=bad)
        with self.assertRaises(ValueError):
            schedule([], policy="missing")
