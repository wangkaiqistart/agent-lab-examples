import json
import tiktoken


def get_weather(city):
    return {"city": city, "temp": 22, "condition": "晴"}


def trace_agent_loop():
    enc = tiktoken.encoding_for_model("gpt-4o")
    rows = [
        {"role": "system", "content": "根据查询结果回答天气问题。"},
        {"role": "user", "content": "北京今天天气怎么样？"},
    ]

    def show(label):
        body = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
        print(label, len(rows), "条消息，序列化后", len(enc.encode(body)), "个 Token")
        for row in rows:
            print(row["role"], row.get("tool_call_id", ""), row.get("tool_calls") or row.get("content"))

    show("初始")
    request = {"id": "w1", "type": "function", "function": {
        "name": "get_weather", "arguments": '{"city":"北京"}'
    }}
    rows.append({"role": "assistant", "tool_calls": [request]})
    result = get_weather(**json.loads(request["function"]["arguments"]))
    rows.append({"role": "tool", "tool_call_id": request["id"],
                 "content": json.dumps(result, ensure_ascii=False)})
    show("第一轮")
    rows.append({"role": "assistant", "content": f"北京{result['condition']}，{result['temp']} ℃。"})
    show("第二轮")
    return rows


if __name__ == "__main__":
    trace_agent_loop()
