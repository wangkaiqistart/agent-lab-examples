catalog = [
    {"sku": "A", "persons": 2, "rain": True, "price": 69900, "stock": 3},
    {"sku": "B", "persons": 2, "rain": True, "price": 169900, "stock": 2},
]
eligible = [p for p in catalog if p["persons"] == 2 and p["rain"]
            and p["price"] <= 150000 and p["stock"] > 0]
assert len(eligible) == 1
product = eligible[0]
quantity = version = 0
receipts, handoffs, pending = {}, set(), {}
issued = 0

def snapshot():
    return (version, product["sku"], quantity, quantity * product["price"])

def change(user, key, op, amount):
    global version, quantity
    if user != "小林" or op not in ("add", "set") or type(amount) is not int or amount < 1:
        raise ValueError("无效操作")
    if not isinstance(key, str) or not key.strip():
        raise ValueError("请求键为空")
    request = (user, key)
    intent = (product["sku"], op, amount)
    if request in receipts:
        old, answer = receipts[request]
        if old != intent:
            raise ValueError("请求键冲突")
        return answer
    if handoffs:
        raise ValueError("购物车已关闭")
    count = quantity + amount if op == "add" else amount
    if count > product["stock"]:
        raise ValueError("库存不足")
    quantity, version = count, version + 1
    receipts[request] = (intent, snapshot())
    return snapshot()

def prepare(user):
    global issued
    if user != "小林" or not quantity or handoffs:
        raise ValueError("当前无法确认")
    issued += 1
    pending[issued] = snapshot()
    return issued

def confirm(user, number, *, approved):
    if user != "小林" or type(number) is not int or number not in pending:
        return "拒绝"
    quote = pending.pop(number)  # 本人拒绝、报价变化或库存不足，旧号都不能再用。
    if approved is not True or quote != snapshot() or quantity > product["stock"]:
        return "拒绝"
    handoffs.add((user, quote))
    pending.clear()
    return "已交接"

def expect(actual, expected):
    if actual != expected:
        raise AssertionError((actual, expected))

for key in [" ", None]:
    try:
        change("小林", key, "add", 1)
    except ValueError as exc:
        assert str(exc) == "请求键为空" and not receipts
    else:
        raise AssertionError("未拦住无效请求键")
old = change("小林", "r1", "add", 1)
expect(change("小林", "r1", "add", 1), old)
assert quantity == 1
try:
    change("小林", "r1", "set", 2)
except ValueError as exc:
    assert str(exc) == "请求键冲突"
else:
    raise AssertionError("请求键冲突应被拒绝")
old_id = prepare("小林")
new = change("小林", "r2", "set", 2)
expect(change("小林", "r1", "add", 1), old)
assert quantity == 2
expect(confirm("小林", old_id, approved=True), "拒绝")
cancelled = prepare("小林")
expect(confirm("小林", cancelled, approved=False), "拒绝")
assert not handoffs
expect(confirm("小林", cancelled, approved=True), "拒绝")
assert not handoffs
sold_out = prepare("小林")
product["stock"] = 1
expect(confirm("小林", sold_out, approved=True), "拒绝")
assert not handoffs
product["stock"] = 3
expect(confirm("小林", sold_out, approved=True), "拒绝")
repriced = prepare("小林")
product["price"] += 100
expect(confirm("小林", repriced, approved=True), "拒绝")
assert not handoffs
product["price"] -= 100
fresh = prepare("小林")
expect(confirm("小周", fresh, approved=True), "拒绝")
assert not handoffs
expect(confirm("小林", fresh, approved=True), "已交接")
expect(confirm("小林", fresh, approved=True), "拒绝")
expect(change("小林", "r2", "set", 2), new)
for key in [" ", "r3"]:
    try:
        change("小林", key, "set", 3)
    except ValueError:
        continue
    raise AssertionError("结算后不能改量")
assert len(handoffs) == 1 and new[-1] == 139800
print("重试仍一件｜改量后旧确认失效｜交接一次")
