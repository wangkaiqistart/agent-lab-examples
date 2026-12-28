from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from approval import step


def vote(ticket, role, action, revision=0):
    return dict(ticket=ticket, role=role, version="v2", action=action, revision=revision)


class ApprovalTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "tickets.db"

    def test_order(self):
        for a, b in product(("approve", "reject"), repeat=2):
            ticket = a + "-" + b
            _, pending, events = step(self.db, ticket)
            self.assertEqual(pending, ("lead",))
            self.assertIn("__interrupt__", events)
            step(self.db, ticket, vote(ticket, "lead", a))
            s, pending, events = step(self.db, ticket, vote(ticket, "security", b))
            count = int(a == b == "approve")
            self.assertFalse(pending)
            self.assertEqual([v["action"] for v in s["history"]], [a, b])
            self.assertEqual((s["deployments"], events.count("stage")), (count, count))
            self.assertEqual(s["status"], "await_canary" if count else "rejected")

    def test_replay(self):
        step(self.db, "M9")
        lead = vote("M9", "lead", "approve")
        with self.assertRaises(ValueError):
            step(self.db, "M9", {**lead, "version": "v1"})
        with self.assertRaises(ValueError):
            step(self.db, "M9", {**lead, "revision": False})
        _, pending, _ = step(self.db, "M9", lead)
        self.assertEqual(pending, ("security",))
        with self.assertRaises(ValueError):
            step(self.db, "M9", lead)
        second = vote("M9", "security", "approve")
        result, _, _ = step(self.db, "M9", second)
        self.assertEqual((result["deployments"], len(result["history"])), (1, 2))
        with self.assertRaises(ValueError):
            step(self.db, "M9", second)
        with self.assertRaises(ValueError):
            step(self.db, "M9")

    def test_revision(self):
        step(self.db, "R7")
        step(self.db, "R7", vote("R7", "lead", "approve"))
        s, pending, _ = step(self.db, "R7", vote("R7", "security", "revise"))
        self.assertEqual((s["revision"], pending, s["deployments"]), (1, ("lead",), 0))
        for bad in (vote("R7", "lead", "approve"), vote("R8", "lead", "approve", 1),
                    vote("R7", "security", "approve", 1), vote("R7", "lead", "false", 1)):
            with self.assertRaises(ValueError):
                step(self.db, "R7", bad)
        step(self.db, "R7", vote("R7", "lead", "approve", 1))
        s, _, _ = step(self.db, "R7", vote("R7", "security", "revise", 1))
        self.assertEqual((s["status"], s["deployments"], len(s["history"])),
                         ("incomplete", 0, 4))
