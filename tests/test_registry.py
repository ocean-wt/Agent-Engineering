import unittest
from labs.registry import Spec, call, discover, register


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.tools = {}
        register(self.tools, "pages_v1", Spec("file", "read"))
        register(self.tools, "pages_v2", Spec("document", "read"))
        self.calls = []

    def fetch(self, key):
        self.calls.append(key)
        return {"id": key, "pages": 12, "until": 8}

    def test_registration(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            register(self.tools, "pages_v2", Spec("new", "read"))
        self.assertEqual(discover(self.tools, set()), [])
        self.assertEqual(discover(self.tools, {"read"}), ["pages_v1", "pages_v2"])

    def test_two_versions(self):
        for name, field in (("pages_v1", "file"), ("pages_v2", "document")):
            self.assertEqual(call(self.tools, name, {field: "A"}, {"read"}, self.fetch, 7), 12)
        self.assertEqual(self.calls, ["A", "A"])

    def test_revoked(self):
        with self.assertRaises(PermissionError):
            call(self.tools, "pages_v1", {"file": "A"}, set(), self.fetch, 7)
        self.assertEqual(self.calls, [])

    def test_arguments(self):
        for args in (None, {"file": "A"}, {"document": " "}, {"document": "A", "x": 1}):
            with self.assertRaises(ValueError):
                call(self.tools, "pages_v2", args, {"read"}, self.fetch, 7)
        with self.assertRaisesRegex(ValueError, "unknown tool"):
            call(self.tools, "pages_v3", {}, {"read"}, self.fetch, 7)
        self.assertEqual(self.calls, [])

    def test_expired(self):
        with self.assertRaisesRegex(ValueError, "expired"):
            call(self.tools, "pages_v1", {"file": "A"}, {"read"}, self.fetch, 8)

    def test_bad_output(self):
        for value in (None, {"id": "B"}, {"id": "A", "pages": True, "until": 8}):
            with self.assertRaises(ValueError):
                call(self.tools, "pages_v1", {"file": "A"}, {"read"}, lambda k: value, 7)
