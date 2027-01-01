import unittest
from labs.team import Vote, coordinate, reviewers


class TeamTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b = reviewers(12, 8, "v1")

    def test_one_editor(self):
        self.assertEqual(coordinate([self.b, self.a, self.b], "v1"),
                         ("ready", [("editor", "v1", 20)]))

    def test_missing(self):
        self.assertEqual(coordinate([self.a, self.a], "v1"), ("wait", []))

    def test_conflict(self):
        for role in ("sum", "index"):
            msg = Vote(role, "v1", 21)
            self.assertEqual(coordinate([self.a, self.b, msg], "v1"), ("conflict", []))
        self.assertEqual(coordinate([self.a, Vote("index", "v1", 21)], "v1"),
                         ("conflict", []))

    def test_reject(self):
        for msg in (Vote("sum", "v0", 20), Vote("editor", "v1", 20),
                    Vote("index", "v1", True), Vote("sum", "v1", 0)):
            self.assertEqual(coordinate([msg], "v1"), ("reject", []))

    def test_changed_input(self):
        self.assertEqual(coordinate(reviewers(12, 13, "v2"), "v2"),
                         ("ready", [("editor", "v2", 25)]))
