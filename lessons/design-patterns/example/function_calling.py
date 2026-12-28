import json
from strict_json import load_action

WEATHER = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "查一个城市的天气，不提供未来预报",
        "parameters": {
            "type": "object",
            "properties": {"city": {"type": "string"}},
            "required": ["city"],
            "additionalProperties": False,
        },
    },
}


def agent_with_function_calling(question, client, weather, model="demo"):
    send = client.chat.completions.create
    history = [{"role": "user", "content": question}]
    response = send(model=model, messages=list(history), tools=[WEATHER])
    first = response.choices[0] if response.choices else None
    if (not first or first.finish_reason != "tool_calls" or not first.message.tool_calls
            or getattr(first.message, "refusal", None)
            or getattr(first.message, "function_call", None) is not None):
        raise ValueError("没有完整的查询请求")

    batch = {}
    for call in first.message.tool_calls:
        if not isinstance(call.id, str) or not call.id.strip() or call.id in batch:
            raise ValueError("编号缺失或重复")
        if call.type != "function" or call.function.name != "get_weather":
            raise ValueError("不支持的工具")
        args = load_action(call.function.arguments)
        if not isinstance(args, dict) or set(args) != {"city"}:
            raise ValueError("只接受城市参数")
        city = args["city"]
        if not isinstance(city, str) or not city.strip():
            raise ValueError("城市不能为空")
        batch[call.id] = city.strip()

    history.append(first.message.model_dump(exclude_none=True))
    for call_id, city in batch.items():
        reading = weather(city)
        history.append({"role": "tool", "tool_call_id": call_id,
                        "content": json.dumps({"city": city, "reading": reading}, ensure_ascii=False)})

    response = send(model=model, messages=history)
    last = response.choices[0] if response.choices else None
    if (not last or last.finish_reason != "stop" or getattr(last.message, "tool_calls", None)
            or getattr(last.message, "refusal", None)
            or getattr(last.message, "function_call", None) is not None
            or not isinstance(last.message.content, str) or not last.message.content.strip()):
        raise ValueError("缺少完整摘要")
    return last.message.content.strip()
