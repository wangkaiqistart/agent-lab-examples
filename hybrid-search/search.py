"""手工榜单帮助把检索质量和筛选顺序分开。生产检索应在读入内容前收紧范围。"""

import re
from collections import Counter
from dataclasses import dataclass


@dataclass(frozen=True)
class Node:
    key: str
    project: str
    version: str
    kind: str


NODES = [
    Node("A", "mall", "new", "doc"),
    Node("B", "mall", "new", "doc"),
    Node("C", "mall", "new", "code"),
    Node("D", "mall", "old", "code"),
    Node("E", "bank", "new", "code"),
]


def eligible(nodes, project, version, kind):
    """逐一核对项目、版本与类型。
    未提供明确项目或版本时拒绝请求。"""
    if not all(isinstance(s, str) and s.strip() for s in (project, version)):
        raise ValueError("必须指定项目和版本")
    return {
        n.key
        for n in nodes
        if n.project == project and n.version == version and (kind is None or kind == n.kind)
    }


def hybrid_retrieve(nodes, vector, keyword, *, project, version, kind, k):
    """先删掉不适用候选，再让每条分支贡献至多 k 个名次。
    融合后的来源再查一次。"""
    if type(k) is not int or k < 1:
        raise ValueError("无效的 k")
    if len({n.key for n in nodes}) != len(nodes):
        raise ValueError("来源编号重复")
    allowed = eligible(nodes, project, version, kind)
    score = Counter()
    for branch in [vector, keyword]:
        scoped = [key for key in dict.fromkeys(branch) if key in allowed]
        for position, key in enumerate(scoped[:k], 1):
            score[key] += 1 / (60 + position)
    # 即使将来替换融合器，也要保留交付前的范围检查。
    result = sorted(score, key=lambda key: (-score[key], key))[:k]
    if any(key not in allowed for key in result):
        raise ValueError("返回了范围之外的来源")
    return result


def answer(keys, generate=None):
    """查不到材料与已有材料却生成超时是两种结果，后者保留可人工检查的来源。"""
    if not keys:
        return "no_evidence", [], None
    if generate is None:
        return "retrieved", keys, None
    try:
        text = generate(list(keys))
    except TimeoutError:
        return "generation_timeout", keys, None
    # 只检查编号能否解析到本次来源，语义支持度需要回到原文判断。
    labels = re.findall(r"\[([^\[\]]*)\]", text) if isinstance(text, str) else []
    allowed = {str(index) for index in range(1, len(keys) + 1)}
    if not labels or not set(labels) <= allowed or len(set(keys)) != len(keys):
        return "invalid_citation", keys, None
    return "answered", keys, text


if __name__ == "__main__":
    for kind in ("code", "missing", None):
        result = hybrid_retrieve(
            NODES, "EDCB", "ABCDE", project="mall", version="new", kind=kind, k=3
        )
        print(kind, answer(result))
