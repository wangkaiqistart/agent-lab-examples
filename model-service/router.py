"""按协议过滤的优先级路由。把时间作为参数，测试可以直接跨过冷却窗口。"""

from pathlib import Path

import yaml


class Router:
    def __init__(self):
        self.rules = yaml.safe_load(Path(__file__).with_name("routes.yaml").read_text())
        self.failures = {}
        self.until = {}

    def candidates(self, model, api, now):
        """从公开别名取出有序路由。
        过滤协议不兼容和仍在冷却的目标，不向客户端泄露候选地址。"""
        rows = self.rules["models"].get(model, [])
        return [
            r["provider"]
            for r in rows
            if r["api"] in ("both", api) and self.until.get(r["provider"], 0) <= now
        ]

    def observe(self, provider, ok, now):
        count = 0 if ok else self.failures.get(provider, 0) + 1
        if count >= self.rules["threshold"]:
            self.until[provider] = now + self.rules["cooldown"]
            count = 0
        self.failures[provider] = count
