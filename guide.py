"""把 catalog.json 里审核过的阅读说明写入可直接跟随的 README。"""

from argparse import ArgumentParser
from collections import defaultdict

from verify import ROOT, catalog, focus_case


def topic(lab):
    args, question, expectation, line = focus_case(ROOT / lab["id"], lab)
    install = f"python -m pip install -r {lab['dependencies']}\n" if lab["dependencies"] else ""
    test = (
        "python -m pytest -q"
        if lab["framework"] == "pytest"
        else "python -m unittest discover -v"
    )
    lines = [
        f"# {lab['title']}",
        "",
        lab["summary"],
        "",
        "## 复现",
        "",
        "进入本目录，使用 Python 3.12 的独立环境。"
        + ("先安装当前示例的依赖。" if install else "只需标准库。"),
        "",
        "```sh",
        install + "python " + lab["run"],
        test,
        "```",
        "",
        "## 从代码里找证据",
        "",
    ]
    for file, symbol, heading, detail in lab["steps"]:
        lines += [f"### {heading}", "", f"[`{file} · {symbol}`]({file})　{detail}", ""]
    lines += [
        "## 如何核对结果",
        "",
        f"下面是标准输出。另用 [`{lab['test']}`]({lab['test']}) 核对 {lab['count']} 项测试，诊断日志和测试耗时无需逐字匹配。",
        "",
        "```text",
        lab["output"],
        "```",
        "",
        "## 关键测试",
        "",
        "**" + question + "**",
        "",
        expectation,
        "",
        f"[查看断言 · `{lab['focus']}`]({lab['test']}#L{line})。在当前目录单独运行这项测试。",
        "",
        "```sh",
        "python " + " ".join(args),
        "```",
        "",
        "## 换一个条件",
        "",
        lab["change"],
        "",
        "## 验证边界",
        "",
        lab["boundary"],
        "",
    ]
    if lab["id"] in ("mini-chat", "draft-store"):
        lines += ["[本机启动、HTTP 检查与容器实验](SERVICE.md)", ""]
    if lab["id"] == "first-loop":
        lines += ["[可选的在线对照与费用提示](ONLINE.md)", ""]
    return "\n".join(lines)


def index(labs):
    lines = [
        "# Agent Lab Examples",
        "",
        "从一次工具回填到发布回放，按问题选择可独立运行的 Python 实验。先运行，再读输入、执行记录与断言。每个目录都附有一个可以改变的条件，用来检验你的判断。",
        "",
        "[知识库](https://agent.wwkq.top/kb/) · [源码研究](https://agent.wwkq.top/research/) · [在 Codespaces 中打开](https://codespaces.new/wangkaiqistart/agent-lab-examples)",
        "",
        "## 从一个只用标准库的实验开始",
        "",
        "```sh",
        "cd first-loop",
        "python3 replay_loop.py",
        "python3 -m unittest discover -v",
        "cd ..",
        "```",
        "",
        "固定回复先请求工具，再读回结果。把返回值改掉，检查下一轮输入是否一起改变。所有默认命令都不需要模型账号，不调用付费服务。",
        "",
        "## 验证整个仓库",
        "",
        "在 macOS 或 Linux 仓库根目录执行。使用 Codespaces 时，容器初始化已安装依赖，可以从列出实验开始。",
        "",
        "```sh",
        "python3.12 -m venv .venv",
        "source .venv/bin/activate",
        "python -m pip install -r requirements-dev.txt",
        "python verify.py --list",
        "python verify.py --focus",
        "python verify.py",
        "```",
        "",
        f"共 {len(labs)} 个实验、{sum(lab['count'] for lab in labs.values())} 项测试。只跑指定实验可以用 `python verify.py tool-call-gate refund-approval`。验证程序逐目录启动新进程，对照演示输出与测试收集数，检查阅读说明中的定义。部分实验会运行受控子进程或绑定本机临时端口。容器和在线对照另行选择。",
        "",
        "加上 `--focus` 可跳过演示，每个目录只执行一项关键测试。例如 `python verify.py --focus refund-approval` 会核对并发提交后实际受理了几次。各目录 README 都有独立命令和断言链接。这些测试已经包含在总数中。",
        "",
        "另有独立的容器检查，见 [GitHub Actions](.github/workflows/examples.yml)。在临时环境启动 [Mini Chat](mini-chat/SERVICE.md) 与[草稿服务](draft-store/SERVICE.md)，核对 SSE 分帧、版本冲突、缓存中断以及重启后读回。容器检查需要下载镜像，不计入上述离线测试。",
        "",
        "## 从问题进入源码",
        "",
    ]
    groups = defaultdict(list)
    for lab in labs.values():
        groups[lab["group"]].append(lab)
    for name, rows in groups.items():
        lines += [f"### {name}", "", "| 问题 | 阅读入口 | 测试 |", "| --- | --- | ---: |"]
        for lab in rows:
            folder = lab["id"]
            entry = lab["main"]
            lines.append(
                f"| [{lab['title']}]({folder}/) | [`{folder}/{entry}`]({folder}/{entry}) | {lab['count']} |"
            )
        lines += [""]
    lines += [
        "## 维护示例",
        "",
        "新增主题使用含义明确的英文目录名。放入完整实现、测试与必要的最小输入，固定默认行为，保留失败路径和已知边界。目录中只放可公开的文件。",
        "",
        "在 [catalog.json](catalog.json) 登记入口、观察点、运行输出与测试数量。`focus` 指向一个可独立运行的测试函数，类方法写作 `类名.方法名`。在函数文档字符串中先写问题，空一行后说明输入、预期和失败条件。",
        "",
        "核实预期后执行 `python guide.py` 更新说明，运行 `python verify.py`、`python verify.py --focus` 和 `python guide.py --check`。参考测试的通过记录只属于被运行的版本，改写实现后请重新验收。",
        "",
    ]
    return "\n".join(lines)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    labs = catalog()
    pages = {ROOT / "README.md": index(labs)}
    pages.update({ROOT / key / "README.md": topic(row) for key, row in labs.items()})
    for path, text in pages.items():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                raise SystemExit(f"说明与目录不一致 {path.relative_to(ROOT)}")
        else:
            path.write_text(text, encoding="utf-8")
    print(f"已核对 {len(pages)} 份说明" if args.check else f"已生成 {len(pages)} 份说明")


if __name__ == "__main__":
    main()
