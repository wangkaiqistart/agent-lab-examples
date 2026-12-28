def list_orders(conn, user_id):
    def assemble(key, owner):
        cursor = conn.execute("SELECT sku FROM order_items WHERE order_id = ?", (key,))
        return {"id": key, "user_id": owner, "items": [sku for sku, in cursor]}

    records = conn.execute("SELECT id, user_id FROM orders ORDER BY id")
    return [assemble(*row) for row in records]
