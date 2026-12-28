import os
from command import parse, read_text
from openai import OpenAI

client = OpenAI(api_key=os.environ["DEEPSEEK_API_KEY"], base_url="https://api.deepseek.com")

def search_web(query: str) -> str:
    """模拟搜索工具"""
    return f'搜索结果: 关于"{query}"，找到 3 条相关信息。1) Python 官方文档 2) 教程 3) 示例代码'

def read_file(path: str) -> str:
    """模拟读文件工具"""
    return f"文件 {path} 的内容: def hello(): print('Hello World')"

# 工具注册表
TOOLS = {
    "search_web": search_web,
    "read_file": read_file,
}

# Agent 的核心循环
def agent_loop(user_task: str, max_steps: int = 5):
    """最简单的 Agent 循环: LLM 思考 → 选择工具 → 执行 → 反馈"""
    messages = [
        {"role": "system", "content": f"""你是一个 AI Agent。你可以使用以下工具:
- search_web(query): 搜索网络
- read_file(path): 读取文件

当需要调用工具时，输出格式:
<tool>工具名</tool>
<params>参数</params>

任务完成后，输出:
<done>任务结果</done>"""},
        {"role": "user", "content": user_task},
    ]

    for step in range(max_steps):
        # Step 1: LLM 思考
        resp = client.chat.completions.create(
            model="deepseek-chat",
            messages=messages,
            temperature=0,
        )
        try:
            reply = read_text(resp)
            tool_name, params = parse(reply)
        except ValueError as exc:
            print(f"未完成：{exc}")
            return
        if tool_name == "done":
            print(f"模型给出的摘要：{params}")
            return
        if tool_name not in TOOLS:
            print("未完成：未知工具")
            return
        result = TOOLS[tool_name](params)
        messages.append({"role": "assistant", "content": reply})
        messages.append({"role": "user", "content": f"工具返回: {result}"})

    print("注意：达到最大步数，任务未完成")

# 测试
if __name__ == "__main__":
    agent_loop("搜索 Python 教程并读取 config.py")
