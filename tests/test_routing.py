import unittest
from labs.routing import route


class LessonTests(unittest.TestCase):
    def test_primary(self):
        self.assertEqual(route({"local"}, set(), 4, 100)[0], "primary")

    def test_fallback(self):
        self.assertEqual(route({"local"}, {"primary"}, 4, 90)[0], "backup")

    def test_cost(self):
        name, why = route({"local"}, {"primary"}, 3, 100)
        self.assertIsNone(name)
        self.assertEqual(why["backup"], "cost")
        self.assertEqual(why["cloud"], "policy")

    def test_late(self):
        self.assertEqual(route({"local"}, set(), 10, 69)[0], None)

    def test_cheapest(self):
        self.assertEqual(route({"local", "remote"}, set(), 4, 100)[0], "cloud")

    def test_none(self):
        self.assertIsNone(route(set(), set(), 100, 100)[0])
