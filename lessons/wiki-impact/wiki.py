from collections import defaultdict

parents = {"会话说明": ["登录策略"], "验收页": ["会话说明", "登录策略", "测试规范"],
           "导航页": ["使用说明"]}
def affected(source, links):
    children = defaultdict(set)
    for page, inputs in links.items():
        for item in inputs:
            children[item].add(page)
    seen, todo = {source}, [source]
    while todo:
        for page in children[todo.pop()] - seen:
            seen.add(page)
            todo.append(page)
    return seen - {source}

def audience(page, links, acl, path=frozenset()):
    if page in path:
        return set()
    if page not in links:
        return set(acl.get(page, ()))
    sources = links[page]
    if not sources:
        return set()
    return set.intersection(*(audience(s, links, acl, path | {page}) for s in sources))

assert affected("登录策略", parents) == {"会话说明", "验收页"}
assert affected("使用说明", parents) == {"导航页"}
cycle = {"A": ["B"], "B": ["A"]}
assert affected("A", cycle) == {"B"}
readers = {"登录策略": {"甲", "乙"}, "测试规范": {"乙", "丙"}}
assert not audience("A", cycle, readers)
assert not audience("缺失", parents, readers)
assert not audience("未登记", {"未登记": []}, readers)
before = audience("验收页", parents, readers)
readers["登录策略"].remove("乙")
after = audience("验收页", parents, readers)
assert before == {"乙"} and not after
assert audience("会话说明", parents, readers) == {"甲"}
print("验收页读者", sorted(before), "→", sorted(after))
print("需复核 会话说明、验收页，仅共享读者可见")
