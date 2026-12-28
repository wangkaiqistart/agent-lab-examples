from collections import defaultdict

corpus = {
    "auth": ("v2", "到期即无效"),
    "tests": ("v2", "不得修改原测试"),
    "old": ("v1", "到期仍有效"),
    "other": ("v2", "其他项目"),
}
def fuse(lists, visible, version, k=60):
    scores = defaultdict(float)
    for ranking in lists:
        ids = [doc for doc in dict.fromkeys(ranking)
               if doc in visible and doc in corpus and corpus[doc][0] == version]
        for rank, doc in enumerate(ids, 1):
            scores[doc] += 1 / (k + rank)
    return sorted(scores, key=lambda doc: (-scores[doc], doc))

def answer(ids):
    if not {"auth", "tests"} <= set(ids):
        return "证据不足"
    return "，".join(f"{corpus[i][1]} [{i}]" for i in ids)

ranks = [["other", "auth", "auth", "old", "tests"], ["tests", "auth"]]
order = fuse(ranks, {"auth", "tests", "old"}, "v2")
assert order == ["auth", "tests"]
assert answer(order[:1]) == "证据不足"
assert answer(order) == "到期即无效 [auth]，不得修改原测试 [tests]"
print("规则 [auth]，测试限制 [tests]，证据不足时拒答")
