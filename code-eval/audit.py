"""给程序一份固定的项目快照，验收报告里的每一条源码观察。"""

import tokenize
from dataclasses import dataclass
from io import StringIO


@dataclass(frozen=True, order=True)
class Finding:
    path: str
    line: int
    quote: str


def scan(files):
    for path, text in sorted(files.items()):
        if not path.endswith(".py"):
            continue
        for token in tokenize.generate_tokens(StringIO(text).readline):
            # 过滤普通字符串、文档字符串和几乎同名的 TODOING。
            if token.type == tokenize.COMMENT and token.string.lstrip("# ").startswith("TODO:"):
                yield Finding(path, token.start[0], token.string)


def accept(files, report):
    """把现场与报告分别转成集合核对缺失和额外项，另查重复，不能用成功写文件代替验收。"""
    truth = set(scan(files))
    rows = list(report)
    actual = set(rows)
    return {
        "accepted": truth == actual and len(rows) == len(actual),
        "missing": sorted(truth - actual),
        "extra": sorted(actual - truth),
        "duplicates": len(rows) - len(actual),
    }


if __name__ == "__main__":
    files = {"session.py": "# TODO: 补边界测试\n", "example.py": 'text="TODO: 样本文字"'}
    report = list(scan(files))
    print(accept(files, report))
    files["login.py"] = "# TODO: 核对过期时间\n"
    print(accept(files, report))
