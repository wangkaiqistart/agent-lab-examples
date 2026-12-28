"""用户没说收货地区时，即使有库存也不能承诺明天送达。"""


def next_step(context):
    """只知道仓库与库存，仍然缺少目的地。
    明确不能次日达和暂时未知也需要区分。"""
    region = context.get("region")
    if not isinstance(region, str) or not region.strip():
        return "ask_region"
    warehouse = context.get("warehouse")
    if not isinstance(warehouse, str) or not warehouse.strip():
        return "find_stock"
    # 本例只问一件商品。线路次日达不等于仓内有货。
    stock = context.get("stock")
    if type(stock) is not int or stock < 0:
        return "unknown"
    if stock == 0:
        return "find_stock"
    if "tomorrow" not in context:
        return "check_delivery"
    promise = context["tomorrow"]
    if type(promise) is not bool:
        return "unknown"
    return "yes" if promise else "no"


order = {"warehouse": "BJ", "stock": 8}
assert next_step(order) == "ask_region"
order["region"] = "南京"
assert next_step(order) == "check_delivery"
order["tomorrow"] = False
assert next_step(order) == "no"
