from unittest import TestCase

from guard import SOURCES, run, script


class GuardTests(TestCase):
    def test_title_only(self):
        """只有“登录”标题的报告，能让循环正常结束吗？

        同一段轨迹在宽松模式下六轮即可完成，五轮会耗尽预算。
        改用内容校验后出现 FINAL_REJECTED，能区分轮数不足和交付物不合格。
        """
        rows = script("# 登录")
        self.assertEqual(run(rows, 5, False)[0], "MAX_TURNS_EXCEEDED")
        self.assertEqual(run(rows, 6, False)[0], "COMPLETED")
        self.assertEqual(run(rows, 6)[1][-1][0], "FINAL_REJECTED")

    def test_complete(self):
        text = "\n".join(f"{k} · {v}" for k, v in SOURCES.items())
        self.assertEqual(run(script(text))[0], "COMPLETED")

    def test_repair_after_early_final(self):
        body = "\n".join(f"{name} · {relation}" for name, relation in SOURCES.items())
        actions = script("# 登录") + [{"op": "write", "body": body}, {"op": "final"}]
        status, trace, files = run(actions, limit=8)
        self.assertEqual(status, "COMPLETED")
        self.assertEqual(trace[-2][0], "FINAL_REJECTED")
        self.assertEqual(len(trace[-2][1]), 3)
        self.assertEqual(files["artifacts/login-flow.md"], body)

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
