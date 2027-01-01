import unittest
from labs.memory import propose, save, Candidate


class LessonTests(unittest.TestCase):
    def test_temporary(self):
        self.assertIsNone(propose("u", "w", "m", "Only today"))
        self.assertIsNone(propose("u", "w", "m", "20 pages"))

    def test_no_consent(self):
        store = {}
        x = propose("u", "w", "m", "Always use bullets")
        self.assertEqual(save(store, x, None, "u", "w"), "denied")
        self.assertFalse(store)

    def test_separation(self):
        x = propose("u", "w", "m", "Always use bullets")
        for who, scope in [("a", "w"), ("u", "home")]:
            self.assertEqual(save({}, x, x, who, scope), "denied")

    def test_changed(self):
        a, b = [propose("u", "w", ref, "Always use bullets") for ref in ("m", "n")]
        self.assertEqual(save({}, b, a, "u", "w"), "denied")

    def test_replay(self):
        a, b = [propose("u", "w", ref, "Always use bullets") for ref in ("m", "n")]
        store = {}
        results = [save(store, x, x, "u", "w") for x in (a, a, b)]
        self.assertEqual(results, ["saved", "same", "review"])
        self.assertEqual(list(store.values()), [a])

    def test_invalid(self):
        for x in (Candidate("u", "w", "", "format", "bullets"),
                  Candidate("u", "w", "m", "note", "other")):
            self.assertEqual(save({}, x, x, "u", "w"), "denied")
