import unittest
from labs.access import run


class AccessTests(unittest.TestCase):
    def test_preview(self):
        self.assertEqual(run([("read", "input"), ("write", "preview")]),
                         (["read", "written"], "pages=20", "PAGES=20"))

    def test_no_overwrite(self):
        self.assertEqual(run([("write", "input")]), (["denied"], "pages=20", None))

    def test_no_network(self):
        self.assertEqual(run([("read", "input"), ("connect", "web"), ("write", "preview")]),
                         (["read", "denied"], "pages=20", None))

    def test_unknown(self):
        for step in (("read", "other"), ("delete", "preview"), ("write", "other")):
            self.assertEqual(run([step]), (["denied"], "pages=20", None))

    def test_new_run(self):
        run([("read", "input"), ("write", "preview")])
        self.assertEqual(run([("write", "preview")]), (["missing input"], "pages=20", None))

    def test_prior_write_visible(self):
        self.assertEqual(run([("read", "input"), ("write", "preview"), ("connect", "web")]),
                         (["read", "written", "denied"], "pages=20", "PAGES=20"))
