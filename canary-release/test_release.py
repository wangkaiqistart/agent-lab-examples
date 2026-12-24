import unittest

from release import compatible, decision, finish, start


class Canary(unittest.TestCase):
    def test_in_flight(self):
        routes = {"pilot": "B"}
        old = start(routes, "pilot")
        routes["pilot"] = "A"
        new = start(routes, "pilot")
        self.assertTrue(compatible("A", finish(new)))
        self.assertFalse(compatible("A", finish(old)))
        self.assertTrue(compatible("B", finish(old)))

    def test_invalid_shape(self):
        for value in ('"ready"', '{"status":"ready","evil":true}', "ready"):
            self.assertFalse(compatible("B", value))

    def test_criteria(self):
        self.assertEqual(decision(100, 5, 2000, False), "expand")
        for row in [(99, 0, 10), (100, 6, 10), (100, 5, 2001)]:
            self.assertEqual(decision(*row, False), "hold")
        self.assertEqual(decision(1, 0, 10, True), "rollback")
