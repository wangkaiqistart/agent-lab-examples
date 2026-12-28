"""把 catalog.json 里审核过的阅读说明写入可直接跟随的 README。"""

import json
from argparse import ArgumentParser
from collections import defaultdict

from verify import ROOT, catalog, focus_case


def reading_paths(labs):
    """用练习目录内的文章索引生成反链。两个跨章实验没有单一主课，单列入口。"""
    lessons = json.loads((ROOT / "lessons/index.json").read_text(encoding="utf-8"))
    choices = {
        "citation-budget": ["retrieval-rank", "context-pack"],
        "usage-ledger": ["platform-replay", "gateway-fallback"],
    }
    for slug, row in lessons.items():
        choices.setdefault(row["study"], []).append(slug)
    if labs.keys() != choices.keys():
        raise ValueError(f"文章与实验的对应关系不全 {labs.keys() ^ choices.keys()}")
    links = {}
    for name, slugs in choices.items():
        slugs.sort(key=lambda slug: slug != name)
        links[name] = [f"[{lessons[s]['title']}]({lessons[s]['url']})" for s in slugs]
    return links


def topic(lab, links):
    args, question, expectation, line = focus_case(ROOT / lab["id"], lab)
    install = f"python -m pip install -r {lab['dependencies']}\n" if lab["dependencies"] else ""
    test = (
        "python -m pytest -q"
        if lab["framework"] == "pytest"
        else "python -m unittest discover -v"
    )
    prompt = (ROOT / lab["id"] / "prompt.txt").read_text(encoding="utf-8")
    for value in ("Python 3.12", lab["run"], lab["test"], test):
        if value not in prompt:
            raise ValueError(f"{lab['id']}/prompt.txt 缺少 {value}")
    lines = [
        f"# {lab['title']}",
        "",
        lab["summary"],
        "",
        " · ".join(
            [
                "[独立实现提示词](prompt.txt)",
                f"[在线读源码](https://agent.wwkq.top/research/{lab['id']}/)",
            ]
        ),
        "",
        "相关笔记　" + " · ".join(links),
        "",
        "## 复现",
        "",
        lab["before"],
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
        f"演示的标准输出如下。上面的测试命令在本目录共收集 {lab['count']} 项，关键用例见 [`{lab['test']}`]({lab['test']})。",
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
    if lab["id"] == "evidence-fields":
        lines += [
            "## TMS 练习 · 两次点击，一条复核单",
            "",
            "在同一目录运行 `python receipt.py`。模型只提议查询，操作人和权限来自宿主。"
            "第一版没有实收证据。第二版补拍后，调度员确认把 18 箱的候选交给复核员。",
            "",
            "```text",
            "初查 needs_review，补证 18 箱，交接 queued，重试 already_queued，复核单 1 条",
            "```",
            "",
            "把操作人的交接权限撤掉，重新提交原确认会得到 `denied`。换一版回单则返回 `stale`。"
            "并发、补证与重试的断言在 [test_receipt.py](test_receipt.py)，已包含在上面的测试命令中。",
            "",
            "练习假设工具返回可信的版本号，确认由宿主传入。SQLite 只保证本地队列去重，"
            "查询回单和写队列之间没有跨服务事务。",
            "",
        ]
    if lab.get("extras"):
        lines.extend(["## 同一目录里的扩展练习", ""])
        for filename, _, detail in lab["extras"]:
            if filename not in prompt:
                raise ValueError(f"{lab['id']}/prompt.txt 没有说明 {filename}")
            lines.append(f"- [`python {filename}`]({filename})　{detail}")
        lines.append("")
    if lab["id"] in ("mini-chat", "draft-store"):
        lines += ["[本机启动、HTTP 检查与容器实验](SERVICE.md)", ""]
    if lab["id"] == "first-loop":
        lines += ["[可选的在线对照与费用提示](ONLINE.md)", ""]
    if lab["id"] == "loop-stop":
        lines += [
            "[进入 pi 0.84.4 的 TypeScript 实验](pi/README.md)，核对八轮回复、七次工具执行和实际写出的文件。这里的 Python 断言只覆盖停止策略。",
            "",
        ]
    if lab["id"] == "model-harness":
        lines += [
            "想从除法审查换到工单分流，打开[工单与修改计划](https://agent.wwkq.top/kb/lesson/model-harness/)。两份示例分别验证只读建议和业务审批，工单工程位于仓库根目录下的 `lessons/model-harness/example/`。",
            "",
        ]
    if lab["id"] == "mcp-session":
        lines += [
            "本目录是标准库实现的 stdio 子集。需要 SDK 握手与模型消息回填时，请看仓库内的 `lessons/mcp-session/example/`。该工程的服务名和订单状态单独定义。",
            "",
        ]
    return "\n".join(lines)


def index(labs, links):
    lines = [
        "# Agent Lab Examples",
        "",
        "学习 Agent 时，我会先预测程序下一步做什么，再看实际的消息、调用次数和写入记录。这里有两种走法。",
        "",
        "- **跟着文章动手**　从 [练习目录](lessons/README.md) 找到本篇。先读 `prompt.txt` 自己写，再运行单文件参考实现。有 `steps.txt` 时可以继续做分步任务，`example/` 里另有独立工程。",
        "- **带着问题读源码**　从下方索引进入研究实验。每个目录包含复现说明、一份独立实现提示词、测试和可改的条件。研究代码与同名文章练习可能使用不同样本。",
        "",
        "习惯先跑程序，可以从 [工具回填](first-loop/) 开始，再跟 [工单分流](lessons/model-harness/example/)、[按日查单](tool-call-gate/) 和 [pi 循环](loop-stop/pi/) 走一遍。最后用 [SQLite 恢复审批](interrupt-resume/) 和 [新旧版本配对](paired-eval/) 核对交付。",
        "",
        "![跟笔记练习时从 lessons 进入本篇目录，先读提示词再运行单文件。研究源码时从仓库根目录选择对应实验，按各自说明核对输出和测试。](docs/assets/learning-paths.svg)",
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
        "## 跨章练习 · 一张运输回单如何交给人工复核",
        "",
        "先读[工具授权](tool-call-gate/)和[重复申请](refund-approval/)，再进 [TMS 回单复核](evidence-fields/)。"
        "运行 `python receipt.py`，把一张运单从缺少证据跟到人工确认。试着同时提交两次，再重开数据库数复核单。"
        "这里用本地标注练习判断和交接，不接入真实运输系统。",
        "",
        "## 准备环境和运行回归",
        "",
        "Python 3.12 用于研究实验。单文件练习另用 Bash 和 Node.js 24，后者可直接运行这里的 TypeScript。pi 工程按各目录的锁文件执行 npm ci。首次安装依赖需要联网，默认实验使用本地数据。",
        "",
        "如要对接自己的模型，先读 [可选配置与费用说明](first-loop/ONLINE.md)。只在命令行环境中提供必要配置。预设响应、虚拟时钟和固定订单只验证程序路径，不代表在线模型表现或真实业务结果。",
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
        "python guide.py --check",
        "python verify_lessons.py",
        "```",
        "",
        f"`verify.py` 覆盖 {len(labs)} 个研究实验、{sum(lab['count'] for lab in labs.values())} 项测试。只跑指定实验可以用 `python verify.py tool-call-gate refund-approval`。验证程序逐目录启动新进程，对照演示输出与测试收集数，检查阅读说明中的定义。扩展练习另跑入口、核对关键输出，不计作新增测试。部分实验会运行受控子进程或绑定本机临时端口。容器和在线对照另行选择。",
        "",
        "加上 `--focus` 可跳过演示，每个目录只执行一项关键测试。例如 `python verify.py --focus refund-approval` 会核对并发提交后实际受理了几次。各目录 README 都有独立命令和断言链接。这些测试已经包含在总数中。",
        "",
        "`verify_lessons.py` 在独立临时目录运行每份练习。只运行一篇可用 `python verify_lessons.py model-harness`。Python 先用普通模式，再加 `-O` 复跑，两次都核对退出码和末行。扩展工程按各自的 README 安装依赖并单独验收。",
        "",
        "调试时保留普通模式。`-O` 会删掉 `assert` 语句，连写在里面的函数调用也会跳过。限流和用量结算等练习用标准库 `unittest.TestCase` 检查实际请求和账本，两种模式都会执行这些检查。",
        "",
        "另有独立的容器检查，见 [GitHub Actions](.github/workflows/examples.yml)。在临时环境启动 [Mini Chat](mini-chat/SERVICE.md) 与[草稿服务](draft-store/SERVICE.md)，核对 SSE 分帧、版本冲突、缓存中断以及重启后读回。另在 [Compose 练习](lessons/compose/) 核对同一请求号的重试与删除。容器检查需要下载镜像，不计入上述离线测试。",
        "",
        "## 从问题进入源码",
        "",
    ]
    groups = defaultdict(list)
    for lab in labs.values():
        groups[lab["group"]].append(lab)
    for name, rows in groups.items():
        lines += [
            f"### {name}",
            "",
            "| 问题与运行说明 | 笔记 | 源码 | 测试 |",
            "| --- | --- | --- | ---: |",
        ]
        for lab in rows:
            folder = lab["id"]
            entry = lab["main"]
            lines.append(
                f"| [{lab['title']}]({folder}/) | {links[folder][0]} | [`{entry}`]({folder}/{entry}) | {lab['count']} |"
            )
        lines += [""]
    lines += [
        "## 维护示例",
        "",
        "`lessons/` 与对应文章下载包同源。更新练习时，在知识库运行 `python3 scripts/examples.py --export-lessons 新目录`，核对导出差异后同步。不要把本机环境、缓存或运行产物带进来。",
        "",
        "新增主题使用含义明确的英文目录名。放入完整实现、测试与必要的最小输入，固定默认行为，保留失败路径和已知边界。目录中只放可公开的文件。",
        "",
        "在 [catalog.json](catalog.json) 登记阅读准备、入口、观察点、运行输出与测试数量。`focus` 指向一个可独立运行的测试函数，类方法写作 `类名.方法名`。在函数文档字符串中先写问题，空一行后说明输入、预期和失败条件。",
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
    links = reading_paths(labs)
    pages = {ROOT / "README.md": index(labs, links)}
    pages.update(
        {ROOT / key / "README.md": topic(row, links[key]) for key, row in labs.items()}
    )
    for path, text in pages.items():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                raise SystemExit(f"说明与目录不一致 {path.relative_to(ROOT)}")
        else:
            path.write_text(text, encoding="utf-8")
    print(f"已核对 {len(pages)} 份说明" if args.check else f"已生成 {len(pages)} 份说明")


if __name__ == "__main__":
    main()
