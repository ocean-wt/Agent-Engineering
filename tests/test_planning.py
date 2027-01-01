import unittest
from graphlib import CycleError, TopologicalSorter
from labs.planning import plan


class PlanTests(unittest.TestCase):
    def test_join(self):
        jobs = {"total": ["B", "A"], "B": [], "A": []}
        self.assertEqual(plan(jobs), [["A", "B"], ["total"]])

    def test_cycle(self):
        with self.assertRaises(CycleError):
            plan({"A": ["B"], "B": ["A"]})

    def test_missing(self):
        with self.assertRaisesRegex(ValueError, "unknown"):
            plan({"A": ["B"]})

    def test_empty(self):
        self.assertEqual(plan({}), [])

    def test_wait_for_both(self):
        graph = TopologicalSorter({"total": ["A", "B"]})
        graph.prepare()
        self.assertCountEqual(graph.get_ready(), ["A", "B"])
        graph.done("A")
        self.assertEqual(graph.get_ready(), ())
        graph.done("B")
        self.assertEqual(graph.get_ready(), ("total",))
