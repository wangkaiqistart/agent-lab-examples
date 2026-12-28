history = [{"role": "system", "content": "只使用本次查询结果。"},
           {"role": "user", "content": "比较北京和上海的天气。"},
           {"role": "assistant", "calls": {"a": "北京", "b": "上海"}}]
results = [{"role": "tool", "tool_call_id": "b", "data": (29, 15, 5)},
           {"role": "tool", "tool_call_id": "a", "data": (27, 30, 4)}]

def match(calls, rows):
    if any(not isinstance(key, str) or not key.strip() for key in calls):
        raise ValueError("请求编号必须为非空字符串")
    pending = calls.copy()
    by_id = {}
    for row in rows:
        if row.get("role") != "tool" or not isinstance(row.get("tool_call_id"), str):
            raise ValueError("工具结果缺少角色或调用编号")
        key = row["tool_call_id"]
        if key not in pending:
            raise ValueError("重复或未知调用")
        reading = dict(zip(("temp", "pm25", "uv"), row["data"], strict=True))
        by_id[key] = {"city": pending.pop(key), **reading}
    if pending:
        raise ValueError("缺少结果")
    return by_id

calls = history[-1]["calls"]
for bad in [results[:1], results * 2, [dict(results[0], tool_call_id="c")],
            [dict(results[0], role="user"), results[1]]]:
    try:
        match(calls, bad)
    except ValueError:
        continue
    raise AssertionError("不完整的消息进入下一轮")
for invalid in ("", " ", "\n", None, 1):
    try:
        match({invalid: "北京"}, [dict(results[0], tool_call_id=invalid)])
    except ValueError:
        continue
    raise AssertionError("请求和结果的编号不能同时为空或无效")
report = match(calls, results)
history.extend(results)
assert report["a"]["city"] == "北京" and report["a"]["pm25"] == 30
assert report["b"]["city"] == "上海" and report["b"]["uv"] == 5
same_city = match({"a": "北京", "b": "北京"}, results)
assert same_city["a"]["temp"] == 27 and same_city["b"]["temp"] == 29
print(f"北京 {report['a']['temp']} ℃｜上海 {report['b']['temp']} ℃｜乱序回填正确")
