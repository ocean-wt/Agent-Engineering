import unittest
from labs.attention import attention, softmax


class AttentionTests(unittest.TestCase):
    def setUp(self):
        self.q = [[0, 0], [1, 0]]
        self.k = [[1, 0], [0, 1]]

    def test_causal(self):
        rows = attention(self.q, self.k, [12, 8])
        self.assertEqual(rows[0], ([1.0, 0.0], 12.0))
        self.assertAlmostEqual(rows[1][0][0], 0.66976155)
        self.assertAlmostEqual(rows[1][1], 10.6790462)

    def test_future(self):
        for causal, expected in ((True, 12), (False, 46)):
            result = attention(self.q, self.k, [12, 80], causal)
            self.assertEqual(result[0][1], expected)

    def test_unit_sum(self):
        for weights, value in attention(self.q, self.k, [5, 5]):
            self.assertAlmostEqual(sum(weights), 1)
            self.assertAlmostEqual(value, 5)

    def test_shift(self):
        self.assertEqual(softmax([1000, 1000]), [0.5, 0.5])
        self.assertEqual(softmax([1001, 1000]), softmax([1, 0]))

    def test_inputs(self):
        for q, k, v in (([], [], []), ([[1]], [], [1]), ([[]], [[]], [1]),
                        ([[1]], [[1, 2]], [1])):
            with self.assertRaises(ValueError):
                attention(q, k, v)

    def test_single(self):
        self.assertEqual(attention([[3]], [[4]], [7]), [([1.0], 7.0)])
