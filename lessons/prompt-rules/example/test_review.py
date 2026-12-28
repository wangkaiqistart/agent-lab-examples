import json
from types import SimpleNamespace
from unittest.mock import Mock
from review_code import CODE_REVIEW_SYSTEM_PROMPT, review_code

client = Mock()
create = client.chat.completions.create
sample = "def total(x, y):\n    return x + y"
row = {"line": 2, "evidence": "return x + y", "suggestion": "注明参数类型"}
report = {"status": "issues", "findings": [row]}
msg = SimpleNamespace(content=json.dumps(report))
choice = SimpleNamespace(finish_reason="stop", message=msg)
create.return_value.choices = [choice]
text = review_code(sample, client, "demo")
assert "## 审查结论" in text and "## 依据与建议" in text and "第 2 行" in text
assert json.loads(review_code(sample, client, "demo", "json")) == report
messages = create.call_args.kwargs["messages"]
assert messages[0] == {"role": "system", "content": CODE_REVIEW_SYSTEM_PROMPT}
assert messages[1] == {"role": "user", "content": sample}
for status, label in (("ok", "未发现问题"), ("missing", "信息不足")):
    msg.content = json.dumps({"status": status, "findings": []})
    assert label in review_code(sample, client, "demo")

for bad in [{"status": "ok"}, report | {"extra": True}, report | {"status": "ok"},
            {"status": "issues", "findings": [row | {"line": 1}]},
            {"status": "issues", "findings": [row | {"evidence": "x + y"}]},
            {"status": "issues", "findings": [row | {"suggestion": ""}]}]:
    msg.content = json.dumps(bad)
    try:
        review_code(sample, client, "demo")
    except ValueError:
        continue
    raise AssertionError("不完整的报告进入了渲染")
for raw in ('{"status":"issues","status":"ok","findings":[]}',
            '{"status":"issues","findings":[{"line":1,"line":2,"evidence":"return x + y","suggestion":"注释"}]}'):
    msg.content = raw
    try:
        review_code(sample, client, "demo")
    except ValueError:
        continue
    raise AssertionError("报告含重复字段")
msg.content = json.dumps(report)
msg.function_call = {"name": "lookup"}
try:
    review_code(sample, client, "demo")
except ValueError:
    del msg.function_call
else:
    raise AssertionError("工具提议不能当成审查报告")
choice.finish_reason = "length"
try:
    review_code(sample, client, "demo")
except ValueError as exc:
    assert "未完整" in str(exc)
else:
    raise AssertionError("截断的报告不能验收")
print("角色分离，截断报告被拒绝")
