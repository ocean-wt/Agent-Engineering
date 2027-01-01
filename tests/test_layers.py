import unittest
from labs.layers import IMAGE, Instance


class LayerTests(unittest.TestCase):
    def test_inactive(self):
        item = Instance()
        with self.assertRaises(RuntimeError):
            item.read("draft")
        item.start()
        item.stop()
        with self.assertRaises(RuntimeError):
            item.write("draft", "x")

    def test_restart(self):
        item = Instance()
        item.start()
        item.write("draft", "new")
        item.stop()
        item.start()
        self.assertEqual(item.read("draft"), "new")

    def test_separate(self):
        a, b = Instance(), Instance()
        a.start()
        b.start()
        a.write("draft", "x")
        self.assertEqual(b.read("draft"), "base")
        self.assertEqual(IMAGE["draft"], "base")

    def test_shared(self):
        volume = {}
        a, b = Instance(volume), Instance(volume)
        a.start()
        b.start()
        self.assertIsNone(a.read("draft"))
        a.write("draft", "x")
        self.assertEqual(b.read("draft"), "x")
        a.write("tool", "v2")
        self.assertEqual(b.read("tool"), "v1")

    def test_distinct_mounts(self):
        a, b = Instance({}), Instance({})
        a.start()
        b.start()
        a.write("draft", "x")
        self.assertIsNone(b.read("draft"))

    def test_readonly(self):
        with self.assertRaises(TypeError):
            IMAGE["draft"] = "x"
