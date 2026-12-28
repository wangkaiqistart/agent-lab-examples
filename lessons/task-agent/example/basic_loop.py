from command import parse

INDEX = {"配置": "config", "说明": "notes"}
FILES = {"config": "local", "notes": "示例说明"}


def search_web(query):
    """固定索引模拟搜索，只返回已登记的文件名。"""
    return INDEX[query]


def read_file(path):
    return FILES[path]


def agent_loop(task, propose, max_steps=5):
    tools = {"search": search_web, "read": read_file}
    observations = []
    for _ in range(max_steps):
        try:
            name, value = parse(propose(task, observations))
            if name == "done":
                return "候选", value, observations
            observations.append((name, value, tools[name](value)))
        except (KeyError, ValueError):
            return "指令无效", None, observations
    return "达到上限", None, observations


if __name__ == "__main__":
    def replay(task, observations):
        if not observations:
            return f"<tool>search</tool><params>{task}</params>"
        name, _, result = observations[-1]
        if name == "search":
            return f"<tool>read</tool><params>{result}</params>"
        return f"<done>{result}</done>"

    state, answer, trace = agent_loop("配置", replay)
    assert trace == [("search", "配置", "config"), ("read", "config", "local")]
    assert (state, answer) == ("候选", "local")
    print(state, answer, trace)
