"""受控样本中的规则变化。文件摘要标识版本，是否生效来自人工指定的状态。"""

import re
from hashlib import sha256
from pathlib import Path

from corpus.app.auth import issue_token

BASE = Path(__file__).parent
PARENTS = {
    "会话说明": {"登录规则", "源码"},
    "登录问答": {"会话说明", "测试说明"},
    "接口说明": {"源码"},
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def duration(path):
    # 仅解析样本中约定的句式。缺失或多条记录时要复核，不能猜。
    matches = re.findall(r"有效期为 (\d+) 分钟", path.read_text(encoding="utf-8"))
    if len(matches) != 1:
        raise ValueError("规则时长不唯一")
    return int(matches[0])


def impact(source, parents=PARENTS):
    seen = {source}
    while True:
        following = {p for p, dependencies in parents.items() if dependencies & seen}
        if following <= seen:
            return seen - {source}
        seen.update(following)


def can_read(page, user, acl, visiting=frozenset()):
    # 只信来源权限，派生页要能向上查到所有来源。未解依赖和环都不发布。
    if page in visiting:
        return False
    if page not in PARENTS:
        return user in acl.get(page, set())
    parents = PARENTS[page]
    # all([]) 为真，但来源清单为空时无法确定派生页的可见范围。
    return bool(parents) and all(can_read(link, user, acl, visiting | {page}) for link in parents)


def review():
    older = BASE / "corpus/docs/session-rules.md"
    active = BASE / "update/session-rules.md"
    return {
        "changed": digest(older) != digest(active),
        "rules": (duration(older), duration(active)),
        "implementation": issue_token(0)["expires_at"],
        "recheck": sorted(impact("登录规则")),
    }


if __name__ == "__main__":
    result = review()
    before, after = result["rules"]
    print(f"批准规则 {before} → {after} 分钟，当前代码 {result['implementation']} 分钟")
    print("待核对", "、".join(result["recheck"]))
