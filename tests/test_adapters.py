import unittest
from labs.adapters import Event, adapt


class AdapterTests(unittest.TestCase):
    def test_equivalent(self):
        expected = [Event("delta", "20"), Event("end", "stop")]
        self.assertEqual(list(adapt("mock", [dict(text="20", done=True, done_reason="stop")])), expected)
        frames = [dict(response="20", done=False), dict(response="", done=True, done_reason="stop")]
        self.assertEqual(list(adapt("ollama", frames)), expected)

    def test_incomplete(self):
        self.assertEqual(list(adapt("mock", [])), [Event("error", "incomplete")])
        self.assertEqual(list(adapt("ollama", [dict(response="2", done=False)]))[-1],
                         Event("error", "incomplete"))

    def test_reason(self):
        for reason in ("length", "stop"):
            self.assertEqual(list(adapt("ollama", [dict(response="", done=True, done_reason=reason)])),
                             [Event("end", reason)])
        self.assertEqual(list(adapt("mock", [dict(text="", done=True)])),
                         [Event("end", "unspecified")])

    def test_provider_error(self):
        frames = [{"error": "busy"}, {"response": "late", "done": True}]
        self.assertEqual(list(adapt("ollama", frames)), [Event("error", "busy")])

    def test_bad_frame(self):
        for frame in (None, {}, {"response": 2, "done": False},
                      {"response": "", "done": "false"}, {"text": "ok", "done": False}):
            self.assertEqual(list(adapt("ollama", [frame])), [Event("error", "bad frame")])
        self.assertEqual(list(adapt("mock", [dict(text="", done=True, done_reason=None)])),
                         [Event("error", "bad reason")])

    def test_unknown(self):
        with self.assertRaises(ValueError):
            list(adapt("other", []))
