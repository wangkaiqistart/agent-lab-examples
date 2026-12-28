from collections import defaultdict
from unittest import TestCase

test = TestCase()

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

test.assertEqual(affected("登录策略", parents), {"会话说明", "验收页"})
test.assertEqual(affected("使用说明", parents), {"导航页"})
cycle = {"A": ["B"], "B": ["A"]}
test.assertEqual(affected("A", cycle), {"B"})
readers = {"登录策略": {"甲", "乙"}, "测试规范": {"乙", "丙"}}
test.assertFalse(audience("A", cycle, readers))
test.assertFalse(audience("缺失", parents, readers))
test.assertFalse(audience("未登记", {"未登记": []}, readers))
before = audience("验收页", parents, readers)
readers["登录策略"].remove("乙")
after = audience("验收页", parents, readers)
test.assertEqual(before, {"乙"})
test.assertFalse(after)
test.assertEqual(audience("会话说明", parents, readers), {"甲"})
print("验收页读者", sorted(before), "→", sorted(after))
print("需复核 会话说明、验收页，仅共享读者可见")
