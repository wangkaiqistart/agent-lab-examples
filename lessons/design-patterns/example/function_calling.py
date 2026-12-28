import os
"""OpenAI Function Calling 格式——更可靠的工具调用"""
from openai import OpenAI

client = OpenAI(api_key=os.environ["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com")

# 工具定义（OpenAI 标准格式）
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取指定城市的当前天气",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名，如 'Beijing'"},
                    "unit": {"type": "string", "enum": ["celsius", "fahrenheit"], "default": "celsius"},
                },
                "required": ["city"],
            },
        },
    }
]

def agent_with_function_calling(user_message: str) -> str:
    """Agent 循环——用原生 Function Calling"""
    messages = [
        {"role": "system", "content": "你是天气助手。用 get_weather 工具获取天气数据。"},
        {"role": "user", "content": user_message},
    ]

    resp = client.chat.completions.create(
        model="deepseek-chat",
        messages=messages,
        tools=tools,
        tool_choice="auto",
    )

    msg = resp.choices[0].message

    if not msg.tool_calls:
        return msg.content or ""

    # 一条 assistant 消息里可能有多个调用，每个调用分别对应一条结果。
    import json
    messages.append(msg.model_dump(exclude_none=True))
    for call in msg.tool_calls:
        try:
            args = json.loads(call.function.arguments)
            if call.function.name != "get_weather" or not isinstance(args.get("city"), str):
                raise ValueError("未知工具或参数缺失")
            weather_result = f"{args['city']}: 晴, 22°C"  # 天气替身
        except (ValueError, TypeError, AttributeError):
            weather_result = "工具或参数无效"
        messages.append({"role": "tool", "tool_call_id": call.id, "content": weather_result})
    final = client.chat.completions.create(model="deepseek-chat", messages=messages)
    return final.choices[0].message.content or ""
