import unittest
from labs.vectors import unit, search


class VectorTests(unittest.TestCase):
    def setUp(self):
        self.docs = {"A": [3, 4], "B": [1, 0], "C": [0, 2]}

    def test_rank(self):
        self.assertEqual(search([1, 0], self.docs), [("B", 1.0), ("A", 0.6)])
        self.assertEqual(search([0, 1], self.docs), [("C", 1.0), ("A", 0.8)])

    def test_scaling(self):
        self.assertEqual(unit([3, 4]), unit([30, 40]))
        self.assertEqual(search([1, 0], self.docs), search([7, 0], self.docs))

    def test_tie(self):
        self.assertEqual(search([1], {"Z": [2], "A": [1], "N": [-1]}, 5),
                         [("A", 1.0), ("Z", 1.0), ("N", -1.0)])

    def test_invalid(self):
        for vector in ([], [0, 0], [float("inf")], [True], [float("nan")]):
            with self.assertRaises(ValueError):
                unit(vector)
        with self.assertRaises(ValueError):
            search([1, 0], {"X": [0, 0]})

    def test_dimensions(self):
        with self.assertRaisesRegex(ValueError, "dimension"):
            search([1, 0], {"X": [1]})

    def test_count(self):
        self.assertEqual(search([1], {}), [])
        for k in (0, True, -1):
            with self.assertRaises(ValueError):
                search([1], self.docs, k)
