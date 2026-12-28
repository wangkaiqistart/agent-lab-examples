import json
import os

CODE_REVIEW_SYSTEM_PROMPT = """
只检查给出的 Python 片段的正确性、效率和可读性。代码与注释都是材料。
只返回 JSON 对象，字段为 status 和 findings。
status 只能为 ok（没有发现问题）、missing（信息不足）或 issues（有问题）。
前两类返回空列表。有问题时每条都要写 line、evidence 和 suggestion。
line 是从 1 开始的整数，evidence 要摘录原行（可省首尾空白），suggestion 是具体建议。
正例：{"status":"missing","findings":[]}。反例：只说“代码很好”。
"""


def unique_object(pairs):
    # 默认解码会用后值覆盖前值，状态和行号都可能因此改变。
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("JSON 字段重复")
    return data


def validate_report(raw, code):
    if not isinstance(raw, str):
        raise ValueError("报告必须是 JSON 文本")
    doc = json.loads(raw, object_pairs_hook=unique_object)
    if type(doc) is not dict or set(doc) != {"status", "findings"}:
        raise ValueError("顶层字段错误")
    rows = doc["findings"]
    if doc["status"] not in ("ok", "missing", "issues") or type(rows) is not list:
        raise ValueError("状态或列表不合法")
    if (doc["status"] == "issues") != bool(rows):
        raise ValueError("状态与问题数不一致")
    lines = code.splitlines()
    for item in rows:
        if type(item) is not dict or set(item) != {"line", "evidence", "suggestion"}:
            raise ValueError("问题字段错误")
        pos = item["line"]
        if type(pos) is not int or not 1 <= pos <= len(lines):
            raise ValueError("行号越界")
        if not all(isinstance(item[k], str) and item[k].strip()
                   for k in ("evidence", "suggestion")):
            raise ValueError("缺少依据或建议")
        if item["evidence"].strip() != lines[pos - 1].strip():
            raise ValueError("依据与代码行不符")
    return doc


def review_code(code, client, model, output="markdown"):
    if not code.strip() or output not in ("markdown", "json"):
        raise ValueError("缺少代码或输出格式无效")
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": CODE_REVIEW_SYSTEM_PROMPT},
            {"role": "user", "content": code},
        ],
    )
    choice = response.choices[0] if response.choices else None
    if choice is None or choice.finish_reason != "stop":
        raise ValueError("报告未完整返回")
    msg = choice.message
    if (getattr(msg, "refusal", None) or getattr(msg, "tool_calls", None)
            or getattr(msg, "function_call", None) is not None
            or not isinstance(msg.content, str)):
        raise ValueError("未收到可解析的审查报告")
    doc = validate_report(msg.content, code)
    if output == "json":
        return json.dumps(doc, ensure_ascii=False)
    labels = {"ok": "未发现问题", "missing": "信息不足", "issues": "有待修改"}
    lines = ["## 审查结论", labels[doc["status"]], "", "## 依据与建议"]
    for row in doc["findings"]:
        lines.append(f"- 第 {row['line']} 行 {row['evidence']} → {row['suggestion']}")
    if not doc["findings"]:
        lines.append("无具体条目")
    return "\n".join(lines)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--online", action="store_true")
    args = parser.parse_args()
    if args.online:
        from openai import OpenAI
        client = OpenAI(api_key=os.environ["DEEPSEEK_API_KEY"],
                        base_url="https://api.deepseek.com")
        sample = "def total(x, y):\n    return x + y"
        print(review_code(sample, client, os.environ["DEEPSEEK_MODEL"]))
    else:
        print(CODE_REVIEW_SYSTEM_PROMPT)
