"""用独立 Python 进程核对演示输出和测试收集，避免不同目录下的同名模块相互污染。"""

import argparse
import ast
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def catalog():
    rows = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
    labs = {row["id"]: row for row in rows}
    actual = {f.parent.name for f in ROOT.glob("*/test_*.py")}
    if len(rows) != len(labs) or set(labs) != actual:
        raise ValueError(f"目录重复或漏登记 {set(labs) ^ actual}")
    return labs


def focus_case(folder, lab):
    """从测试本身读取观察点。函数改名、断言或说明消失时，文档检查要能发现。"""
    filename = lab["test"]
    symbol = lab["focus"]
    tree = ast.parse((folder / filename).read_text(encoding="utf-8"))
    for part in symbol.split("."):
        nodes = [node for node in tree.body if getattr(node, "name", None) == part]
        if len(nodes) != 1:
            raise ValueError(f"{filename} 无法唯一定位 {symbol}")
        tree = nodes[0]
    if not isinstance(
        tree, (ast.FunctionDef, ast.AsyncFunctionDef)
    ) or not tree.name.startswith("test_"):
        raise ValueError(f"{symbol} 需要指向一个测试函数")
    question, _, detail = (ast.get_docstring(tree) or "").partition("\n\n")
    if not question or not detail:
        raise ValueError(f"{symbol} 需要说明输入和预期")
    assertions = [
        n.lineno
        for n in ast.walk(tree)
        if isinstance(n, ast.Assert)
        or isinstance(n, ast.Call)
        and getattr(n.func, "attr", "").startswith("assert")
    ]
    if not assertions:
        raise ValueError(f"{symbol} 缺少可定位的断言")
    if lab["framework"] == "pytest":
        args = ["-m", "pytest", "-q", filename + "::" + symbol.replace(".", "::")]
    elif lab["framework"] == "unittest":
        args = ["-m", "unittest", "-v", Path(filename).stem + "." + symbol]
    else:
        raise ValueError(lab["framework"])
    return args, question, "".join(detail.splitlines()), min(assertions)


def check_references(folder, lab):
    """说明中的符号要能在对应文件里唯一定位。实际行号由知识站从固定提交计算。"""
    for entry in ("main", "run", "test", "dependencies"):
        if lab[entry] and not (folder / lab[entry]).is_file():
            raise FileNotFoundError(lab[entry])
    for name, marker, description in lab.get("extras", []):
        if (
            not re.fullmatch(r"[a-z][a-z0-9_]*\.py", name)
            or not (folder / name).is_file()
            or not marker.strip()
            or not description.strip()
        ):
            raise ValueError(f"扩展练习缺少入口或核对条件 {name}")
    if lab["run"].startswith("test_") or lab["count"] < 1:
        raise ValueError("演示和测试必须分开")
    for file, symbol, _, _ in lab["steps"]:
        tree = ast.parse((folder / file).read_text(encoding="utf-8"))
        matches = [node for node in ast.walk(tree) if getattr(node, "name", None) == symbol]
        if len(matches) != 1:
            raise ValueError(f"{file} 无法唯一定位 {symbol}")


def run_python(folder, *args):
    env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    # 所有默认实验都只使用本地替身，移除可选在线入口的环境配置。
    for key in (
        "OPENAI_API_KEY",
        "OPENAI_BASE_URL",
        "OPENAI_MODEL",
        "PYTHONPATH",
        "PYTHONOPTIMIZE",
        "PYTEST_ADDOPTS",
    ):
        env.pop(key, None)
    run = subprocess.run(
        [sys.executable, *args],
        cwd=folder,
        env=env,
        encoding="utf-8",
        capture_output=True,
        timeout=90,
        check=False,
    )
    if run.returncode:
        raise RuntimeError(run.stdout + "\n" + run.stderr)
    return run.stdout.strip(), run.stderr.strip()


def check(folder, lab, *, focus=False):
    check_references(folder, lab)
    args, *_ = focus_case(folder, lab)
    if not focus:
        output, _ = run_python(folder, lab["run"])
        if output != lab["output"]:
            raise ValueError(f"输出与目录不一致，请先复核行为变化。实际输出\n{output}")
        for name, marker, _ in lab.get("extras", []):
            extra_output, _ = run_python(folder, name)
            if marker not in extra_output:
                raise ValueError(f"{name} 缺少预期输出 {marker!r}，实际得到 {extra_output!r}")
        args = (
            ["-m", "pytest", "-q", "--disable-warnings", "-p", "no:cacheprovider"]
            if lab["framework"] == "pytest"
            else ["-m", "unittest", "discover", "-q"]
        )
    stdout, stderr = run_python(folder, *args)
    if lab["framework"] == "pytest":
        log = stdout
        found = re.search(r"(\d+) passed\b", log)
        if "skipped" in log or "xfailed" in log or "xpassed" in log:
            raise ValueError(log)
    else:
        log = stderr
        found = re.search(r"Ran (\d+) tests?\b", log)
        if not log.endswith("OK"):
            raise ValueError(log)
    # 不能仅凭测试进程正常退出就宣称通过，discover 没有收集到测试也要拦截。
    expected = 1 if focus else lab["count"]
    if not found or int(found[1]) != expected:
        raise ValueError(f"预期 {expected} 项测试，实际记录\n{log}")
    return int(found[1])


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("names", nargs="*", help="可选的实验目录名，默认验证全部")
    mode = args.add_mutually_exclusive_group()
    mode.add_argument("--list", action="store_true", help="仅打印实验目录和主题")
    mode.add_argument("--focus", action="store_true", help="逐个单独运行每个实验的关键测试")
    options = args.parse_args()
    labs = catalog()
    names = list(dict.fromkeys(options.names)) or list(labs)
    if set(names) - labs.keys():
        args.error("未知实验，请用 --list 查看可选目录")
    passed = 0
    for name in names:
        lab = labs[name]
        if options.list:
            print(name, lab["title"])
            continue
        print(f"{name:<24}", end=" ", flush=True)
        count = check(ROOT / name, lab, focus=options.focus)
        passed += count
        print(f"{lab['focus']} 通过" if options.focus else f"输出一致，{count} 项通过")
    if not options.list:
        if not options.focus:
            extras = sum(len(labs[name].get("extras", [])) for name in names)
            print(f"另核对 {extras} 个扩展练习的关键输出。")
        print(f"共核对 {len(names)} 个实验，{passed} 项测试通过。")


if __name__ == "__main__":
    main()
