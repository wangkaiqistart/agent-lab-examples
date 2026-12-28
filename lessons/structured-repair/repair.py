import json

def run(replies, search):
    errors = []
    for attempt in range(3):
        raw = replies(errors.copy())
        try:
            data = json.loads(raw)
            if type(data) is not dict:
                raise ValueError("需要对象")
            field = {"search": "query", "final": "answer"}.get(data.get("action"))
            if not field or set(data) != {"action", field}:
                raise ValueError("动作与字段不匹配")
            value = data[field]
            if type(value) is not str or not value.strip():
                raise ValueError("需要非空文本")
        except (ValueError, TypeError) as exc:
            errors.append(str(exc))
            continue
        return search(value) if field == "query" else value
    return "人工复核"

calls = []
seen = []
answers = iter(['{"action":"search"}', '{"action":"search","query":"退款规则"}'])

def reply(errors):
    seen.append(errors)
    return next(answers)

result = run(reply, lambda q: calls.append(q) or "已检索")
search_count = len(calls)
assert result == "已检索"
assert calls == ["退款规则"] and seen == [[], ["动作与字段不匹配"]]
calls.clear()
direct = run(lambda _: '{"action":"final","answer":"请联系售后"}', calls.append)
assert direct == "请联系售后"
for bad in ("?", "[]", '{"action":"search","query":3}', '{"action":"search","query":" "}',
            '{"action":"final","query":"退款","answer":"不应混填"}'):
    attempts = []
    result = run(lambda errors: attempts.append(len(errors)) or bad, calls.append)
    assert result == "人工复核"
    assert attempts == [0, 1, 2] and not calls
print(f"修复成功 {search_count} 次查询，持续失败 {len(calls)} 次查询")
