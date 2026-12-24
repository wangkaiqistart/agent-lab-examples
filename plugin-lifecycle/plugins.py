"""宿主拥有清理清单。即便扩展初始化没返回也能撤销部分注册。"""


class PluginManager:
    def __init__(self):
        self.tools = {}
        self.actions = {}

    def register(self, owner, name, handler):
        """注册名称之前检查冲突，用闭包保留本次取得的资源，避免错误删除后来者。"""
        if owner not in self.actions or name in self.tools:
            raise ValueError("注册冲突")
        self.tools[name] = handler

        def remove():
            if self.tools.get(name) is handler:
                del self.tools[name]

        self.actions[owner].append(remove)

    def load(self, owner, apply):
        """插件的初始化函数可能在返回之前抛错，所以宿主必须在调用它之前准备好清理清单。"""
        if owner in self.actions:
            raise ValueError("插件已存在或清理未完成")
        self.actions[owner] = []
        try:
            apply(lambda name, fn: self.register(owner, name, fn), self.actions[owner].append)
        except Exception as exc:
            errors = self.unload(owner)
            if errors:
                raise ExceptionGroup("加载和回滚均失败", [exc, *errors]) from exc
            raise

    def unload(self, owner):
        """清理按相反顺序执行，逐项收集异常。
        只把没完成的项留给下一次调用。"""
        failed = []
        errors = []
        for undo in reversed(self.actions.get(owner, [])):
            try:
                undo()
            except Exception as exc:
                errors.append(exc)
                failed.append(undo)
        if failed:
            # 保留原登记次序，下次仍从最后取得的资源开始。
            self.actions[owner] = list(reversed(failed))
        else:
            self.actions.pop(owner, None)
        return errors


def demo():
    manager = PluginManager()
    log = []

    def close():
        if "B" not in log:
            log.append("B")
            raise RuntimeError("临时错误")
        log.append("B")

    def apply(register, undo):
        register("orders", lambda: [])
        undo(lambda: log.append("A"))
        undo(close)
        undo(lambda: log.append("C"))

    manager.load("store", apply)
    for _ in range(2):
        errors = manager.unload("store")
        print("清理", " ".join(log), "错误", len(errors), "工具", list(manager.tools))
    return log, manager


if __name__ == "__main__":
    demo()
