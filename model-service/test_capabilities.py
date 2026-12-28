import unittest
from unittest.mock import Mock

from capabilities import Pool


class Routing(unittest.TestCase):
    def test_weights_and_isolation(self):
        pool = Pool()
        self.assertEqual(
            [pool.select("agent-default", "chat", 0, 4)[0] for _ in range(6)],
            ["fast", "fast", "precise"] * 2,
        )
        self.assertEqual(pool.select("agent-default", "json", 0, 4), ["precise", "spare"])
        self.assertEqual(pool.select("agent-default", "json", 0, 2), [])
        self.assertEqual(pool.trace[-1]["excluded"]["fast"], "unsupported")
        self.assertEqual(pool.trace[-1]["excluded"]["precise"], "over_budget")
        self.assertNotIn("spare", pool.select("agent-default", "stream", 0, 4))

    def test_unknown_cost_and_recovery(self):
        pool = Pool()
        send = Mock(side_effect=[TimeoutError(), ("答复", 8)])
        self.assertEqual(pool.execute(send, run="R", step="S", now=1), "答复")
        self.assertEqual([row["units"] for row in pool.trace if "units" in row], [None, 8])
        self.assertNotIn("fast", pool.select("agent-default", "chat", 30, 4))
        self.assertIn("fast", pool.select("agent-default", "chat", 31, 4))
        with self.assertRaises(RuntimeError):
            pool.execute(send, alias="missing", run="R", step="S", now=1)
        self.assertEqual(send.call_count, 2)
