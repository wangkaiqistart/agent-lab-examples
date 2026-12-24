"""只保留一次工具请求如何回填。复杂的模型响应解析见 agent_loop_demo.py。"""


def loop(ask, tools, question, limit=8):
    history = [{"role": "user", "content": question}]
    for _ in range(limit):
        reply = ask(history.copy())
        history.append(reply)
        if "tool" not in reply:
            return reply["content"]
        # 工具只从程序给出的清单中取得。先保存请求，再追加结果。
        result = tools[reply["tool"]](**reply["args"])
        history.append({"role": "tool", "content": result})
    raise RuntimeError("轮数用尽")


def scripted(messages):
    if messages[-1]["role"] == "tool":
        return {"role": "assistant", "content": str(messages[-1]["content"])}
    return {"role": "assistant", "tool": "multiply", "args": {"a": 12, "b": 12}}


if __name__ == "__main__":
    print(loop(scripted, {"multiply": lambda a, b: a * b}, "十二的平方"))
