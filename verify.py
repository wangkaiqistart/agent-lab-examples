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


def check_references(folder, lab):
    """说明中的符号要能在对应文件里唯一定位。实际行号由知识站从固定提交计算。"""
    for entry in ("main", "run", "test", "dependencies"):
        if lab[entry] and not (folder / lab[entry]).is_file():
            raise FileNotFoundError(lab[entry])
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


def check(folder, lab):
    check_references(folder, lab)
    output, _ = run_python(folder, lab["run"])
    if output != lab["output"]:
        raise ValueError(f"输出与目录不一致，请先复核行为变化。实际输出\n{output}")
    if lab["framework"] == "pytest":
        log, _ = run_python(
            folder, "-m", "pytest", "-q", "--disable-warnings", "-p", "no:cacheprovider"
        )
        found = re.search(r"(\d+) passed\b", log)
        if "skipped" in log or "xfailed" in log or "xpassed" in log:
            raise ValueError(log)
    else:
        _, log = run_python(folder, "-m", "unittest", "discover", "-q")
        found = re.search(r"Ran (\d+) tests?\b", log)
        if not log.endswith("OK"):
            raise ValueError(log)
    # 不能仅凭测试进程正常退出就宣称通过，discover 没有收集到测试也要拦截。
    if not found or int(found[1]) != lab["count"]:
        raise ValueError(f"预期 {lab['count']} 项测试，实际记录\n{log}")
    return int(found[1])


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("names", nargs="*", help="可选的实验目录名，默认验证全部")
    args.add_argument("--list", action="store_true", help="仅打印实验目录和主题")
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
        count = check(ROOT / name, lab)
        passed += count
        print(f"输出一致，{count} 项通过")
    if not options.list:
        print(f"共核对 {len(names)} 个实验，{passed} 项测试通过。")


if __name__ == "__main__":
    main()
