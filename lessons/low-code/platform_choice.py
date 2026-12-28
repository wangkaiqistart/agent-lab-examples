candidates = {
    "可视化原型": {"检索", "授权", "引用", "人工确认"},
    "代码原型": {"检索", "授权", "引用", "人工确认", "幂等", "补偿"},
}

def qualify(required):
    gaps = {name: sorted(required - passed) for name, passed in candidates.items()}
    return [name for name in gaps if not gaps[name]], gaps

faq, _ = qualify({"检索", "授权", "引用"})
write, missing = qualify({"授权", "人工确认", "幂等", "补偿"})
unknown, _ = qualify({"跨区域容灾"})
assert len(faq) == 2 and write == ["代码原型"]
assert set(missing["可视化原型"]) == {"幂等", "补偿"} and not unknown
# 撤掉一项必需能力，即使其他条件都满足，也不能继续写入。
candidates["代码原型"].remove("幂等")
assert qualify({"授权", "人工确认", "幂等", "补偿"})[0] == []
print(f"内部问答 {len(faq)} 个候选｜带审批写入 {len(write)} 个候选｜新要求待验证")
