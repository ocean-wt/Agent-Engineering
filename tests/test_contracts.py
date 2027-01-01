import json
import unittest
from labs.contracts import check


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.item = dict(version=1, task="T", pages=20)

    def test_valid(self):
        self.assertEqual(check(json.dumps(self.item), "T"), 20)

    def test_missing(self):
        for key in self.item:
            other = self.item.copy()
            del other[key]
            with self.assertRaisesRegex(ValueError, "missing " + key):
                check(json.dumps(other), "T")

    def test_type(self):
        for pages in ("20", True, 20.0, 0, -1, None):
            with self.assertRaisesRegex(ValueError, "pages"):
                check(json.dumps(dict(self.item, pages=pages)), "T")

    def test_scope(self):
        for patch, reason in [({"task": "S"}, "wrong task"), ({"task": " "}, "task"),
                              ({"version": True}, "version"), ({"version": 2}, "version"),
                              ({"note": 2}, "extra field")]:
            with self.assertRaisesRegex(ValueError, reason):
                check(json.dumps({**self.item, **patch}), "T")

    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError, "duplicate pages"):
            check('{"version":1,"task":"T","pages":20,"pages":25}', "T")

    def test_invalid(self):
        for raw in ("[]", "{", "null"):
            with self.assertRaises(ValueError):
                check(raw, "T")
