import tempfile
import unittest
from itertools import product
from pathlib import Path

from release_graph import REQUIRED, advance, decision


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        p = tempfile.TemporaryDirectory()
        self.addCleanup(p.cleanup)
        self.db = Path(p.name) / "test.db"

    def test_matrix(self):
        for a, b in product((True, False), repeat=2):
            key = f"{a}-{b}"
            self.assertEqual(advance(self.db, key)[1], ("lead",))
            self.assertEqual(advance(self.db, key, vote=decision("lead", a))[1], ("security",))
            state, remaining = advance(self.db, key, vote=decision("security", b))
            self.assertEqual(state["votes"], {"lead": a, "security": b})
            self.assertEqual(state["deployments"], int(a and b))
            self.assertEqual(remaining, ())

    def test_bad_checks(self):
        valid = [(k, True) for k in REQUIRED]
        for i, checks in enumerate(
            [
                [],
                valid[:-1],
                valid + valid[:1],
                [(k, False) for k in REQUIRED],
                [(k, "true") for k in REQUIRED],
            ]
        ):
            state, todo = advance(self.db, str(i), checks=checks)
            self.assertEqual((state["status"], todo), ("invalid", ()))

    def test_stale(self):
        advance(self.db, "R")
        for vote in [
            decision("security", True),
            dict(decision("lead", True), version="v1"),
            decision("lead", "yes"),
            {"role": "lead", "version": "v2"},
        ]:
            with self.assertRaises(ValueError):
                advance(self.db, "R", vote=vote)
        self.assertEqual(advance(self.db, "R", vote=decision("lead", True))[1], ("security",))

    def test_cannot_create_twice(self):
        advance(self.db, "R")
        with self.assertRaises(ValueError):
            advance(self.db, "R")

    def test_refusal_cannot_be_overridden(self):
        """负责人拒绝后，安全审核人通过能覆盖前一票吗？

        在同一张工单上重开检查点，先提交拒绝，再提交同意。
        最终状态必须为 rejected，不能只读取最后一张票。
        """
        from review import review

        self.assertEqual(review(self.db), "rejected")

    def test_interrupt_payload_matches_the_persisted_next_node(self):
        from langgraph.checkpoint.sqlite import SqliteSaver
        from langgraph.types import Command
        from release_graph import graph

        config = {"configurable": {"thread_id": "T"}}
        initial = {
            "version": "v2",
            "checks": [(key, True) for key in sorted(REQUIRED)],
            "votes": {},
            "deployments": 0,
            "status": "new",
        }
        for request, expected in (
            (initial, "lead"),
            (Command(resume=decision("lead", True)), "security"),
            (Command(resume=decision("security", True)), None),
        ):
            with SqliteSaver.from_conn_string(str(self.db)) as store:
                app = graph(store)
                updates = list(app.stream(request, config, stream_mode="updates"))
                state = app.get_state(config)
            pauses = [entry.value for row in updates for entry in row.get("__interrupt__", ())]
            if expected:
                self.assertEqual(pauses, [{"role": expected, "version": "v2"}])
                self.assertEqual(state.next, (expected,))
                self.assertEqual(state.values["deployments"], 0)
            else:
                self.assertEqual(pauses, [])
                self.assertEqual(state.next, ())
                self.assertEqual(state.values["deployments"], 1)
        with self.assertRaises(ValueError):
            advance(self.db, "T", vote=decision("security", True))
        with SqliteSaver.from_conn_string(str(self.db)) as store:
            self.assertEqual(graph(store).get_state(config).values["deployments"], 1)
