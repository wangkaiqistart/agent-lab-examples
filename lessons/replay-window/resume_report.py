from collections import deque
from unittest import TestCase

test = TestCase()

identity = ("thread-7", "run-1")
timeline = ["A 提出问题", "B 旧规则已过期", "C 新规则有效", "D 报告草稿"]
archive = {(*identity, seq): text for seq, text in enumerate(timeline, 1)}
window = deque(archive.items(), maxlen=2)

def resume(source, cursor, saved):
    if source != identity or type(cursor) is not int or not 0 <= cursor <= 4:
        raise ValueError("运行或游标不匹配")
    events = dict(window)
    result = []
    for seq in range(cursor + 1, 5):
        key = (*source, seq)
        # dict.get 的默认参数会提前求值，命中窗口时不要顺手读取归档。
        entry = events[key] if key in events else saved.get(key)
        # 练习已知每个序号的预期事件。键存在，也要核对内容。
        if not isinstance(entry, str) or entry != timeline[seq - 1]:
            return "暂停", result
        result.append(entry)
    return "已接续", result

class Archive(dict):
    def get(self, key):
        reads.append(key)
        return super().get(key)

reads = []
status, recovered = resume(identity, 1, Archive(archive))
test.assertEqual(status, "已接续")
test.assertEqual(reads, [(*identity, 2)])
test.assertEqual(recovered[0], "B 旧规则已过期")
rules = {"旧规则"}
for event in recovered:
    if event == "B 旧规则已过期":
        rules.discard("旧规则")
    elif event == "C 新规则有效":
        rules.add("新规则")
test.assertEqual(rules, {"新规则"})
test.assertEqual(resume(identity, 1, {})[0], "暂停")
for wrong in ("", " ", 2, "C 新规则有效", "B 旧规则仍有效"):
    test.assertEqual(resume(identity, 1, {(*identity, 2): wrong}), ("暂停", []))
test.assertEqual(resume(identity, 1, {("thread-7", "run-2", 2): "错误来源"})[0], "暂停")
test.assertEqual(resume(identity, 2, {}), ("已接续", ["C 新规则有效", "D 报告草稿"]))
test.assertEqual(resume(identity, 4, {}), ("已接续", []))
try:
    resume(("thread-7", "run-2"), 1, archive)
except ValueError:
    pass
else:
    raise AssertionError("混入其他运行")
print("补回 B 后排除旧规则｜缺少原记录时暂停")
