def list_orders(conn, user_id):
    orders = conn.execute('SELECT id, user_id FROM orders WHERE user_id = ? ORDER BY id', (user_id,))
    ids = {i: dict(id=i, user_id=u, items=[]) for i, u in orders}
    for key, sku in conn.execute('SELECT order_id,sku FROM order_items JOIN orders ON orders.id=order_items.order_id WHERE user_id = ? ORDER BY sku', (user_id,)):
        ids[key]['items'].append(sku)
    return list(ids.values())
