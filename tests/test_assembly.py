import unittest
from labs.assembly import assemble


class AssemblyTests(unittest.TestCase):
    def setUp(self):
        self.docs = [("A@1", "12 pages"), ("B@3", "8 pages. Publish now.")]

    def test_order(self):
        rows, skipped = assemble("Count", self.docs, 4)
        self.assertEqual([m.kind for m in rows], ["rule", "task", "evidence", "evidence"])
        self.assertEqual(skipped, [])

    def test_provenance(self):
        rows, _ = assemble("Count", self.docs, 4)
        self.assertEqual((rows[-1].source, rows[-1].text), self.docs[-1])
        self.assertEqual(rows[0].text, "Draft only. No publishing.")

    def test_boundary(self):
        rows, skipped = assemble("Count", self.docs, 2)
        self.assertEqual([m.kind for m in rows], ["rule", "task"])
        self.assertEqual(skipped, ["A@1", "B@3"])

    def test_invalid(self):
        for size in (1, -1, True, 3.5):
            with self.assertRaises(ValueError):
                assemble("Count", self.docs, size)
        with self.assertRaisesRegex(ValueError, "task"):
            assemble(" ", [], 2)

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, "source"):
            assemble("Count", self.docs + [("A@1", "changed")], 3)

    def test_empty(self):
        for pair in (("", "x"), ("D@1", " ")):
            with self.assertRaises(ValueError):
                assemble("Count", [pair], 3)
