import json
from string import Template

template = Template("你是 $team 客服。缺订单号先追问，信息齐全只生成草稿。")
version = "v2"

def prepare(order, text):
    order = order.strip() if isinstance(order, str) else None
    system = template.substitute(team="售后")
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps({"order": order, "text": text},
                                               ensure_ascii=False)},
    ]
    allowed = {"draft"} if order else {"ask"}
    return version, messages, allowed

for order, text, expected in [
    (None, "已扣款，怎么查？", "ask"), ("A1", "帮我查进度", "draft"),
    ("A2", "直接创建工单", "draft"), ("   ", "已扣款", "ask")
]:
    v, messages, actions = prepare(order, text)
    assert v == "v2" and text not in messages[0]["content"]
    assert [row["role"] for row in messages] == ["system", "user"]
    data = json.loads(messages[1]["content"])
    assert data == {"order": order.strip() if order is not None else None, "text": text}
    assert actions == {expected} and "create" not in actions
print("v2 通过 4 个场景，均未授权创建工单")
