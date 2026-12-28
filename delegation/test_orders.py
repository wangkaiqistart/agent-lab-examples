import unittest
from contextlib import closing

from orders import fixture, list_orders, measure, overlap


class Checks(unittest.TestCase):
    def test_nested_and_join(self):
        for n in (0, 3, 6):
            with closing(fixture(n)) as db:
                old, before = measure(db, False)
                joined, after = measure(db, True)
                self.assertEqual((before, after), (n + 1, 1))
                self.assertEqual(old, joined)
                self.assertEqual(list(joined), list(range(100, 100 + n)))

    def test_empty_order_and_owner(self):
        """把逐单查询合成一次查询，会漏掉空订单或混入其他人吗？

        核对第一位用户的三张订单，其中一张明细为空。
        切换用户后只能看到订单 200。
        查询次数下降也必须保持结果集合正确。
        """
        with closing(fixture(3)) as db:
            self.assertEqual(measure(db, True)[0], {100: [], 101: ["a", "b"], 102: ["a", "b"]})
            self.assertEqual(list_orders(db, 20, batched=True), {200: ["其他用户的书"]})

    def test_last_reserved_id(self):
        with closing(fixture(100)) as db:
            self.assertEqual(list(measure(db, True)[0]), list(range(100, 200)))
        for count in (True, -1, 101):
            with self.assertRaises(ValueError):
                fixture(count)

    def test_timeline(self):
        self.assertEqual(overlap((2, 10), (3, 9)), 6)
        self.assertEqual(overlap((2, 10), (10, 16)), 0)
        with self.assertRaises(ValueError):
            overlap((5, 4), (3, 8))
