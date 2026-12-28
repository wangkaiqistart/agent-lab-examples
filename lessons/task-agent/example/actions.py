class ActionLayer:
    def __init__(self):
        self.files = {"sales.csv": "month,total\n09,100\n10,120"}
        self.orders = {"A7": {"status": "已签收"}}
        self.reports = {}

    def search_web(self, query: str) -> list[str]:
        """用本地索引模拟检索。"""
        return [name for name in self.files if query in name]

    def read_file(self, path: str) -> str:
        return self.files[path]

    def query_database(self, order_id: str) -> dict:
        return dict(self.orders[order_id])

    def write_file(self, path: str, content: str) -> dict:
        if path != "reports/sales.md" or not content.strip():
            raise ValueError("未授权的写入")
        self.reports[path] = content
        return {"status": "ok", "path": path}

    def execute_code(self, action: str, values: list[int]) -> int:
        """只运行预先实现的聚合函数，不解释外部传入的代码。"""
        if action != "sum" or not all(type(v) is int for v in values):
            raise ValueError("未注册的计算")
        return sum(values)

    def ask_user(self, question: str, options=None) -> dict:
        return {"action": "ask_user", "question": question, "options": options}

    def send_notification(self, message: str) -> dict:
        return {"status": "pending_approval", "message": message}

if __name__ == "__main__":
    tools = ActionLayer()
    path, = tools.search_web("sales")
    rows = tools.read_file(path).splitlines()[1:]
    total = tools.execute_code("sum", [int(row.split(",")[1]) for row in rows])
    tools.write_file("reports/sales.md", f"合计 {total}")
    assert total == 220 and tools.reports["reports/sales.md"] == "合计 220"
    assert tools.send_notification("报告已生成")["status"] == "pending_approval"
    print("合计 220，报告已保存到内存，通知待确认")
