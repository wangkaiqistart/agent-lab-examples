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

assert affected("登录策略", parents) == {"会话说明", "验收页"}
assert affected("使用说明", parents) == {"导航页"}
assert affected("A", {"A": ["B"], "B": ["A"]}) == {"B"}
readers = {"登录策略": {"甲", "乙"}, "测试规范": {"乙", "丙"}}
for page in ["会话说明", "验收页"]:
    readers[page] = set.intersection(*(readers[p] for p in parents[page]))
assert readers["验收页"] == {"乙"}
print("需复核 会话说明、验收页，仅共享读者可见")
