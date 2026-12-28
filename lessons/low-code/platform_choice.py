from unittest import TestCase

test = TestCase()

candidates = {
    "可视化原型": {"检索", "授权", "引用", "人工确认"},
    "代码原型": {"检索", "授权", "引用", "人工确认", "幂等", "补偿"},
}

def qualify(required, records=None):
    if records is None:
        records = candidates
    gaps = {name: sorted(required - passed) for name, passed in records.items()}
    return [name for name in gaps if not gaps[name]], gaps

faq, _ = qualify({"检索", "授权", "引用"})
required = {"授权", "人工确认", "幂等", "补偿"}
write, missing = qualify(required)
unknown, _ = qualify({"跨区域容灾"})
test.assertEqual(len(faq), 2)
test.assertEqual(write, ["代码原型"])
test.assertEqual(set(missing["可视化原型"]), {"幂等", "补偿"})
test.assertFalse(unknown)
# 撤掉一项必需能力，即使其他条件都满足，也不能继续写入。
revised = {**candidates, "代码原型": candidates["代码原型"] - {"幂等"}}
test.assertEqual(qualify(required, revised)[0], [])
test.assertEqual(qualify(required)[0], write)
print(f"内部问答 {len(faq)} 个候选｜带审批写入 {len(write)} 个候选｜新要求待验证")
