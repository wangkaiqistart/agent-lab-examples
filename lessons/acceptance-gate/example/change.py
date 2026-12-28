class PriceDesk:
    def __init__(self):
        self.prices = {"sku-1": 1000}
        self.seen = {}
        self.approvals = set()
        self.floor = 800
        self.writes = 0

    def stage(self, sku, cents):
        if sku not in self.prices or type(cents) is not int or cents < self.floor:
            raise ValueError("商品或价格不符合规则")
        key = f"change-{len(self.seen) + 1}"
        self.seen[key] = (sku, cents, "staged")
        return key

    def apply(self, key):
        if key not in self.seen:
            return "unknown"
        sku, cents, status = self.seen[key]
        if cents < self.floor:
            return "blocked"
        if key not in self.approvals:
            return "pending"
        if status != "staged":
            return "already_applied"
        self.prices[sku] = cents
        self.seen[key] = (sku, cents, "applied")
        self.writes += 1
        return "applied"

    def confirm(self, key):
        # 仅模拟可信宿主入口，不注册为模型工具。
        self.approvals.add(key)
        try:
            return self.apply(key)
        finally:
            self.approvals.discard(key)
