from collections import Counter

corpus = {
    "auth": ("v2", "到期即无效"),
    "tests": ("v2", "不得修改原测试"),
    "intro": ("v2", "登录模块概览"),
    "old": ("v1", "到期仍有效"),
    "other": ("v2", "其他项目"),
}
visible = {"auth", "tests", "intro", "old"}
required = {"auth", "tests"}

def fuse(lists, visible, version):
    scores = Counter()
    for ranking in lists:
        allowed = [i for i in dict.fromkeys(ranking)
                   if i in visible and i in corpus and corpus[i][0] == version]
        for position, key in enumerate(allowed, 1):
            scores[key] += 1 / (60 + position)
    return sorted(scores, key=lambda key: (-scores[key], key))

def rerank(ids, terms):
    return sorted(ids, key=lambda key: -sum(t in corpus[key][1] for t in terms))

def metrics(ids, gold):
    gold = set(gold)
    if not gold:
        raise ValueError("缺少标注")
    found = set(ids) & gold
    return int(bool(found)), len(found) / len(gold), int(found == gold)

def answer(selected, cited):
    cited = tuple(cited)  # 保留引用顺序，也支持只能读取一次的结果。
    keys = set(cited)
    if not keys <= set(selected):
        return "引用越界"
    if not required <= keys:
        return "证据不足"
    return "，".join(f"{corpus[i][1]} [{i}]" for i in cited)

ranks = [["other", "intro", "auth", "auth", "old", "tests"],
         ["intro", "tests", "auth"]]
order = fuse(ranks, visible, "v2")
assert order == ["intro", "auth", "tests"]
assert fuse([ranks[1], ranks[0]], visible, "v2") == order
assert fuse([["intro", "tests", "tests"]], visible, "v2") == ["intro", "tests"]
top = rerank(order, ["到期", "原测试"])[:2]
assert metrics(order[:2], required) == (1, 0.5, 0)
assert metrics(top, required) == (1, 1.0, 1)
print("取两条，重排前", metrics(order[:2], required), "重排后", metrics(top, required))
assert answer(top, top) == "到期即无效 [auth]，不得修改原测试 [tests]"
assert answer(top, iter(top)) == answer(top, top)
assert metrics(iter(top), iter(required)) == (1, 1.0, 1)
assert answer(top, [*top, "intro"]) == "引用越界"
assert answer(top[:1], top[:1]) == "证据不足"
missing = fuse(ranks, visible - {"tests"}, "v2")
assert answer(missing, missing) == "证据不足"
print("规则 [auth]，测试限制 [tests]，证据不足时拒答")
