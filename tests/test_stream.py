import unittest
from labs.stream import replay, sample


class StreamTests(unittest.TestCase):
    def test_sample(self):
        self.assertEqual(replay(sample()), ("共20页", 40, 90, "stop"))

    def test_truncated(self):
        self.assertEqual(replay(sample()[:-1]), ("共20页", 40, None, "incomplete"))
        self.assertEqual(replay(sample()[:1]), ("", None, None, "incomplete"))

    def test_boundaries(self):
        body = b"".join(data for _, data in sample())
        for i in range(len(body) + 1):
            self.assertEqual(replay([(5, body[:i]), (5, body[i:])]), ("共20页", 5, 5, "stop"))

    def test_empty_and_length(self):
        chunks = [(0, b'{"text":""}\n'), (2, b'{"end":"length"}\n')]
        self.assertEqual(replay(chunks), ("", None, 2, "length"))
        self.assertEqual(replay([(0, b'{"text":"x"}\n')])[1], 0)

    def test_bad_event(self):
        for data in (b'{"text":1}\n', b'{"end":"bad"}\n', b"[]\n", b"xxx\n"):
            with self.assertRaises(ValueError):
                replay([(1, data)])

    def test_clock(self):
        with self.assertRaisesRegex(ValueError, "time"):
            replay([(20, b""), (10, b"")])
