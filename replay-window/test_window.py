import unittest

from window import Stream


class Window(unittest.TestCase):
    def setUp(self):
        self.stream = Stream("chat", "job")
        for value in "ABCD":
            self.stream.publish(value)

    def test_evicted_cursor(self):
        self.assertEqual(self.stream.resume("chat", "job", 1)[:2], (1, ["C", "D"]))
        self.assertEqual(self.stream.resume("chat", "job", 2)[:2], (0, ["C", "D"]))
        self.assertEqual(self.stream.resume("chat", "job", 4)[:2], (0, []))

    def test_wrong_scope(self):
        with self.assertRaises(LookupError):
            self.stream.resume("other", "job", 1)
        with self.assertRaises(ValueError):
            self.stream.resume("chat", "job", 5)

    def test_cancel(self):
        self.stream.disconnect("continue")
        self.assertEqual(self.stream.publish("E"), 5)
        self.stream.disconnect("cancel")
        with self.assertRaises(ValueError):
            self.stream.publish("F")
