import sqlite3
import unittest
from contextlib import closing
from app import orders, orders_unfixed

class SmokeTest(unittest.TestCase):
    def test_both_lists_nonempty(self):
        with closing(sqlite3.connect(":memory:")) as conn:
            conn.executescript("""
                CREATE TABLE orders(id, user_id);
                CREATE TABLE order_items(order_id, sku);
                INSERT INTO orders VALUES (7, 10);
            """)
            for version in (orders_unfixed, orders):
                with self.subTest(version=version.__name__):
                    self.assertTrue(version.list_orders(conn, 10))
