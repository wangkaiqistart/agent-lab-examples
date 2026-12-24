"""从一处规则更新反推需要复核的页面，输出的是候选清单，不自动发布。"""

from collections import defaultdict
from hashlib import sha256
from pathlib import Path

from session import refresh_expiry

PAGES = {
    "会话": {"登录规则"},
    "类型对照": {"登录规则", "支付规则"},
    "问答": {"登录规则", "会话"},
    "技术页": {"会话", "实现"},
    "导读": {"问答", "类型对照"},
}


def fingerprint(content):
    return sha256(content).hexdigest()


def validate(draft_inputs, current):
    """来源被删除也算变化，不得拿空文件补空洞。"""
    return sorted(
        name
        for name, digest in draft_inputs.items()
        if name not in current or fingerprint(current[name]) != digest
    )


def affected(changed, pages):
    """把“本页依赖谁”转成“谁需要我”。
    逐层扩展，已访问集合避免循环引用。"""
    users = defaultdict(set)
    for page, sources in pages.items():
        for source in sources:
            users[source].add(page)
    frontier = seen = set(changed)
    layers = []
    while frontier:
        # 同一页面有多条引用，按最短距离进入一次即可。
        frontier = {p for source in frontier for p in users[source]} - seen
        if frontier:
            layers.append(sorted(frontier))
            seen = seen | frontier
    return layers


if __name__ == "__main__":
    policy = Path(__file__).with_name("policy.md").read_bytes()
    before = {"登录规则": fingerprint(policy)}
    print("待核对", affected(before, PAGES))
    print("起草期间变化", validate(before, {"登录规则": policy + b"\n"}))
    print("当前实现", refresh_expiry(100), "现行规则", 100 + 60 * 60)
