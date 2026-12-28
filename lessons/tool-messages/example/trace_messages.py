"""追踪每次请求中角色、调用编号和消息数量的变化。"""
import json, tiktoken

enc = tiktoken.encoding_for_model("gpt-4o")

def trace_agent_loop():
    """打印 Agent 每轮调用 LLM 时的 messages 全貌"""
    messages = [
        {"role": "system", "content": "你是天气助手。用 get_weather(city) 获取天气数据。"},
        {"role": "user", "content": "北京今天天气怎么样？适合户外运动吗？"},
    ]

    def count_tokens(msgs):
        total = 0
        for m in msgs:
            total += len(enc.encode(json.dumps(m, ensure_ascii=False)))
        return total

    print("=" * 60)
    print("第 0 轮 — 初始状态")
    print(f"messages 数: {len(messages)}, Token 数: {count_tokens(messages)}")
    for i, m in enumerate(messages):
        print(f"  [{i}] role={m['role']:9s} | {m['content'][:80]}...")
    print()

    # === 第 1 轮：LLM 决定调工具 ===
    print("=" * 60)
    print("第 1 轮 — LLM 决定调用 get_weather('Beijing')")
    assistant_reply = '{"tool":"get_weather","params":{"city":"Beijing"}}'
    print(f"  LLM 返回: {assistant_reply}")

    # 追加 assistant 消息
    messages.append({
        "role": "assistant", "content": "",
        "tool_calls": [{"id": "call_1", "type": "function", "function": {
            "name": "get_weather", "arguments": json.dumps({"city": "Beijing"})
        }}]
    })
    print(f"  追加 assistant → messages 数: {len(messages)}")

    # 执行工具，追加 tool 消息
    tool_result = json.dumps({"city":"Beijing","temp":22,"condition":"晴","wind":"微风","humidity":"45%"})
    messages.append({"role": "tool", "tool_call_id": "call_1", "content": tool_result})
    print(f"  追加 tool → messages 数: {len(messages)}")
    print(f"  Token 数: {count_tokens(messages)}")

    print("\n  当前 messages 结构:")
    for i, m in enumerate(messages):
        role_label = f"[{m['role']:9s}]"
        content_preview = (m["content"] or "")[:60]
        print(f"    {i:2d} {role_label} {content_preview}...")
    print()

    # === 第 2 轮：LLM 根据结果判断是否需要更多信息 ===
    print("=" * 60)
    print("第 2 轮 — LLM 分析天气结果，判断是否够用")
    assistant_reply2 = "北京今天晴，22°C，微风，湿度45%。非常适合户外运动！建议做好防晒。"
    messages.append({"role": "assistant", "content": assistant_reply2})
    print(f"  LLM 返回最终回答 → 循环结束")
    print(f"  最终 messages 数: {len(messages)}, Token 数: {count_tokens(messages)}")
    print(f"  最终回答: {assistant_reply2}")

trace_agent_loop()
