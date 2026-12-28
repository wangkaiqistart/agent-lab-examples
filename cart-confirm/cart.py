"""每个实例绑定一位用户。金额使用整数分，工具不能传入价格或直接声明结算成功。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Snapshot:
    version: int
    quantity: int
    cents: int


class Cart:
    def __init__(self, unit_cents=12000):
        if type(unit_cents) is not int or unit_cents <= 0:
            raise ValueError("invalid_price")
        self.unit = unit_cents
        self.current = Snapshot(0, 0, 0)
        self.requests = {}
        self.pending = {}
        self.handoffs = []
        self.issued = 0
        self.closed = False

    def change(self, key, action, quantity):
        """重复的同一意图返回原始快照。键相同、动作或数量改变则报告冲突。
        绝对改量和追加数量分开处理。"""
        if (
            not isinstance(key, str)
            or not key.strip()
            or action not in ("add", "set")
            or type(quantity) is not int
            or quantity <= 0
        ):
            raise ValueError("invalid_request")
        intent = (action, quantity)
        if key in self.requests:
            previous, snapshot = self.requests[key]
            if previous != intent:
                raise ValueError("key_conflict")
            return "replayed", snapshot
        if self.closed:
            raise ValueError("closed")
        total = self.current.quantity + quantity if action == "add" else quantity
        self.current = Snapshot(self.current.version + 1, total, total * self.unit)
        self.requests[key] = (intent, self.current)
        return "updated", self.current

    def prepare(self):
        """固定数量、金额和版本，由程序建立待确认状态。
        数量改回原值时旧版本仍然无效。"""
        if self.closed or not self.current.quantity:
            raise ValueError("unavailable")
        self.issued += 1
        self.pending[self.issued] = self.current
        return self.issued, self.current

    def confirm(self, number, *, approved):
        """检查是否收到明确确认、编号是否有效、购物车版本是否变化。
        只把核验通过的快照放进交接列表。"""
        # approved 在调用方由用户交互提供，不能来自模型自拟的参数。
        if type(number) is not int or self.closed or number not in self.pending:
            return "invalid_confirmation"
        snapshot = self.pending.pop(number)
        if approved is not True:
            return "cancelled"
        if self.current != snapshot:
            return "confirmation_stale"
        self.handoffs.append(snapshot)
        self.closed = True
        self.pending.clear()
        return "handoff_ready"


if __name__ == "__main__":
    cart = Cart()
    for n in (1, 1, 2):
        try:
            print(cart.change("K1", "add", n))
        except ValueError as error:
            print(error)
    old, _ = cart.prepare()
    cart.change("K2", "set", 2)
    print(cart.confirm(old, approved=True))
    new, _ = cart.prepare()
    print(
        cart.confirm(new, approved=True), cart.confirm(new, approved=True), len(cart.handoffs)
    )
