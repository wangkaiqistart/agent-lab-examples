"""从临时目录运行单文件练习；扩展工程有各自的依赖、命令和验收。"""

import argparse
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

LESSONS = Path(__file__).resolve().parent / "lessons"
RUNTIMES = {".py": [sys.executable, "-I"], ".ts": ["node"], ".sh": ["bash"]}


def run(slug, lesson):
    entry = lesson["entry"]
    if not re.fullmatch(r"[a-z][a-z0-9-]+", slug) or not re.fullmatch(
        r"[A-Za-z0-9_-]+\.(py|ts|sh)", entry
    ):
        raise ValueError(f"非法练习路径 {slug}/{entry}")
    source = LESSONS / slug / entry
    readme = source.with_name("README.md").read_text(encoding="utf-8")
    if not source.with_name("prompt.txt").read_text(encoding="utf-8").strip():
        raise ValueError(f"{slug} 缺少实现提示词")
    if any(s not in readme for s in (lesson["url"], entry, lesson["expected"])):
        raise ValueError(f"{slug} 说明和清单不符")
    runtime = RUNTIMES[source.suffix]
    last = check_output(source, runtime, lesson["expected"])
    if source.suffix == ".py":
        # -O 会移除 assert。另起一个空目录复跑，只对比退出码和预期末行。
        check_output(source, [*runtime, "-O"], lesson["expected"])
    return f"{slug}  {last}"


def check_output(source, runtime, expected):
    with TemporaryDirectory(prefix="lesson-") as work:
        # 仅复制入口文件，不能借用仓库相邻文件、私有配置或当前工作目录。
        Path(work, source.name).write_bytes(source.read_bytes())
        result = subprocess.run(
            [*runtime, source.name],
            cwd=work,
            env={
                "HOME": work,
                "TMPDIR": work,
                "PATH": os.environ["PATH"],
                "LANG": "en_US.UTF-8",
            },
            capture_output=True,
            text=True,
            timeout=25,
        )
    lines = result.stdout.rstrip().splitlines()
    if result.returncode or not lines or lines[-1] != expected:
        raise RuntimeError(
            f"{source.parent.name}/{source.name} ({runtime}) 退出码 {result.returncode}，预期 {expected!r}，"
            f"末行 {lines[-1:]!r}\n{result.stderr[-500:]}"
        )
    return lines[-1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slugs", nargs="*", help="练习目录名，省略时运行全部")
    args = parser.parse_args()
    lessons = json.loads((LESSONS / "index.json").read_text(encoding="utf-8"))
    actual = {p.parent.name for p in LESSONS.glob("*/README.md")}
    if not lessons or lessons.keys() != actual:
        raise SystemExit(f"练习目录与清单不符 {actual ^ lessons.keys()}")
    names = list(dict.fromkeys(args.slugs)) or list(lessons)
    if unknown := set(names) - lessons.keys():
        parser.error(f"未知练习 {sorted(unknown)}")
    with ThreadPoolExecutor(max_workers=4) as pool:
        for line in pool.map(run, names, (lessons[name] for name in names)):
            print(line)
    print(f"共 {len(names)} 份单文件练习通过")


if __name__ == "__main__":
    main()
