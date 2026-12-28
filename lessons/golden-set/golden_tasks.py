from unittest import TestCase

test = TestCase()

gold = {
    "查看差异": ("diff", "D1"), "定位定义": ("read", "F2"),
    "查询测试": ("test", "T3"), "核对规则": ("read", "R4"),
    "比较版本": ("diff", "D5"),
}
# 每题记录工具、结论是否得到证据支持、引用编号。None 表示没有提出结论。
observed = [("查看差异", "diff", True, "D1"), ("定位定义", "read", True, "F2"),
            ("查询测试", "test", True, "T3"), ("核对规则", "read", False, "R0"),
            ("比较版本", "read", None, None)]


def evaluate(rows):
    rows = list(rows)
    by_task = {task: result for task, *result in rows}
    if len(by_task) != len(rows) or by_task.keys() != gold.keys():
        raise ValueError("题目不全、重复或未知")
    done = tools = unsupported = claims = correct = citations = 0
    for task, (tool, ref) in gold.items():
        used, supported, cited = by_task[task]
        if supported is not None and type(supported) is not bool:
            raise ValueError("支持标签必须是布尔值或 None")
        tools += used == tool
        if supported is not None:
            claims += 1
            unsupported += not supported
        if cited is not None:
            citations += 1
            correct += ref == cited and supported is True
        done += used == tool and supported is True and ref == cited
    return done, tools, unsupported, claims, correct, citations


done, tools, unsupported, claims, correct, citations = evaluate(observed)
test.assertEqual(evaluate(observed[::-1]), evaluate(observed))
same_id = observed.copy()
same_id[3] = ("核对规则", "read", False, "R4")
test.assertEqual(evaluate(same_id)[4], 3)  # 引用编号对了，内容依然不能证明结论。
unknown = [("陌生题", "diff", True, "D1"), *observed[1:]]
for bad in (observed[:-1], observed + observed[:1], unknown):
    try:
        evaluate(bad)
    except ValueError:
        continue
    raise AssertionError("题集校验失效")


def ratio(n, total):
    return f"{n}/{total}" if total else "未知"


test.assertEqual(ratio(0, 0), "未知")
test.assertTrue((done, tools, unsupported, claims, correct, citations) == (3, 4, 1, 4, 3, 4))
print(
    f"任务 {ratio(done, len(gold))}｜工具 {ratio(tools, len(gold))}｜"
    f"无依据 {ratio(unsupported, claims)}｜引用 {ratio(correct, citations)}"
)
