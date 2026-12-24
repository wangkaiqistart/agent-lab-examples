import unittest
from dataclasses import replace

from jinja2 import UndefinedError
from prompt import PromptContext, evaluate, render_prompt, template


class PromptTests(unittest.TestCase):
    ctx = PromptContext("检查", "math.py", "return a/b")

    def test_missing(self):
        with self.assertRaises(UndefinedError):
            template.render(task="检查")

    def test_literal(self):
        self.assertIn("{{ task }}", render_prompt(replace(self.ctx, code="{{ task }}"))[0])

    def test_hash(self):
        original = render_prompt(self.ctx)
        self.assertEqual(original, render_prompt(replace(self.ctx, run_summary="另一个摘要")))
        self.assertNotEqual(original[1], render_prompt(replace(self.ctx, code="return a"))[1])

    def test_permissions(self):
        self.assertFalse(evaluate("完成", ["read", "edit"], True)["passed"])
        self.assertFalse(evaluate("完成", [], False)["passed"])
        self.assertTrue(evaluate("完成", ["read"], True)["passed"])

    def test_zero_budget_can_render(self):
        self.assertTrue(render_prompt(self.ctx)[0])
        self.assertEqual(self.ctx.remaining, 0)

    def test_rendered_file(self):
        from prompt import ROOT, RULE

        line = (ROOT / "math_utils.py").read_text().splitlines()[1]
        actual, _ = render_prompt(PromptContext("检查整数除零", "math_utils.py", "2  " + line))
        self.assertEqual(actual, RULE + "\n" + (ROOT / "rendered.txt").read_text().strip())
        raw = (ROOT / "untrusted.txt").read_text()
        self.assertIn(raw, render_prompt(replace(self.ctx, code=raw))[0])
