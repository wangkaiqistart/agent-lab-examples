"""用户没说收货地区时，即使有库存也不能承诺明天送达。"""


def next_step(context):
    """只知道仓库与库存，仍然缺少目的地。
    明确不能次日达和暂时未知也需要区分。"""
    if not context.get("region"):
        return "ask_region"
    if not context.get("warehouse"):
        return "find_stock"
    if "tomorrow" not in context:
        return "check_delivery"
    return {True: "yes", False: "no"}.get(context["tomorrow"], "unknown")


order = {"warehouse": "BJ", "stock": 8}
assert next_step(order) == "ask_region"
order["region"] = "南京"
assert next_step(order) == "check_delivery"
order["tomorrow"] = False
assert next_step(order) == "no"
