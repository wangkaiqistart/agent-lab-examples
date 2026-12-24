from unittest import TestCase

from guard import SOURCES, run, script


class GuardTests(TestCase):
    def test_title_only(self):
        rows = script("# 登录")
        self.assertEqual(run(rows, 5, False)[0], "MAX_TURNS_EXCEEDED")
        self.assertEqual(run(rows, 6, False)[0], "COMPLETED")
        self.assertEqual(run(rows, 6)[1][-1][0], "FINAL_REJECTED")

    def test_complete(self):
        text = "\n".join(f"{k} · {v}" for k, v in SOURCES.items())
        self.assertEqual(run(script(text))[0], "COMPLETED")

    def test_repeat(self):
        rows = [{"op": "search", "q": q} for q in ["login", "session", "login"]] + [
            {"q": "login", "op": "search"}
        ]
        status, trace, _ = run(rows)
        self.assertEqual((status, len(trace)), ("REPEATED_ACTION", 3))

    def test_stop(self):
        self.assertEqual(run([{"op": "abort"}]), ("ABORTED", [], {}))
        it = iter(script("标题"))
        self.assertEqual(run(it, 3)[0], "MAX_TURNS_EXCEEDED")
        self.assertEqual(next(it)["op"], "write")
