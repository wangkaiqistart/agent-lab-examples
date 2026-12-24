import unittest

from cart import Cart


class Shopping(unittest.TestCase):
    def test_repeat_after_change(self):
        """重放旧加购回执会让购物车从两件退回一件吗？

        先加一件，再把总量设成两件。
        重放返回一件的原始回执，当前总量仍为两件。
        用原键换动作或数量都应报告 key_conflict。
        """
        c = Cart()
        c.change("a", "add", 1)
        c.change("b", "set", 2)
        self.assertEqual(c.change("a", "add", 1)[1].quantity, 1)
        self.assertEqual(c.current.quantity, 2)
        for action, n in [("add", 2), ("set", 1)]:
            with self.assertRaisesRegex(ValueError, "key_conflict"):
                c.change("a", action, n)

    def test_stale_same_quantity(self):
        c = Cart()
        c.change("a", "add", 1)
        old, _ = c.prepare()
        c.change("b", "add", 1)
        c.change("c", "set", 1)
        self.assertEqual(c.confirm(old, approved=True), "confirmation_stale")
        self.assertEqual(c.handoffs, [])

    def test_only_once(self):
        c = Cart()
        with self.assertRaises(ValueError):
            c.prepare()
        c.change("a", "add", 1)
        x, _ = c.prepare()
        y, _ = c.prepare()
        self.assertEqual(c.confirm(x, approved=True), "handoff_ready")
        self.assertEqual(c.confirm(y, approved=True), "invalid_confirmation")
        self.assertEqual(len(c.handoffs), 1)

    def test_no_implicit_yes(self):
        c = Cart()
        c.change("a", "add", 1)
        self.assertEqual(c.confirm(c.prepare()[0], approved="yes"), "cancelled")
