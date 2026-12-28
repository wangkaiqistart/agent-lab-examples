"""从 JSON Lines 文件读消息，逐会话聚合。只统计合格的用户提问。"""

import json
from dataclasses import dataclass, field
from functools import wraps
from pathlib import Path


def counted(func):
    """把统计动作放在外层，只有成功记录问题才累加。"""

    @wraps(func)
    def wrapper(self, *args, **kwargs):
        taken = func(self, *args, **kwargs)
        if taken:
            self.accepted += 1
        return taken

    return wrapper


@dataclass
class Session:
    questions: list[str] = field(default_factory=list)
    accepted: int = 0

    @counted
    def collect(self, row: dict) -> bool:
        text = row.get("content")
        if row.get("role") != "user" or not isinstance(text, str) or not text.strip():
            return False
        self.questions.append(text.strip())
        return True


def summarize(path: Path) -> dict[str, tuple[str, int]]:
    groups: dict[str, Session] = {}
    with path.open(encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            row = json.loads(line)
            key = row.get("session") if isinstance(row, dict) else None
            if not isinstance(key, str) or not key.strip():
                raise ValueError(f"第 {line_no} 行缺少会话编号")
            groups.setdefault(key, Session()).collect(row)
    return {key: (s.questions[-1], s.accepted) for key, s in groups.items() if s.questions}


if __name__ == "__main__":
    print(summarize(Path(__file__).with_name("messages.jsonl")))
