"""启动本仓库提供的 Bash 示例，在带空格的临时目录运行一个最小测试。"""

import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def run_check(folder, *, passing):
    """为子进程显式设置 Python 环境并传递完整路径，参数列表避免带空格的路径被拆开。"""
    test = folder / "test_sample.py"
    test.write_text("def test_sample():\n    assert " + str(passing) + "\n")
    env = dict(os.environ)
    # 检查脚本使用 python，确保它属于执行本实验的虚拟环境。
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env["PATH"]
    return subprocess.run(
        ["bash", str(ROOT / "check.sh"), str(folder)],
        env=env,
        text=True,
        capture_output=True,
        timeout=20,
        check=False,
    )


def pipe_demo():
    """统计行数的命令能正常结束。
    开启 pipefail 才可以从管道状态察觉前一段的失败。"""
    output = subprocess.run(
        ["bash", str(ROOT / "pipe.sh")], text=True, capture_output=True, check=True, timeout=5
    )
    print("行数、状态、行数、状态", output.stdout.split())


if __name__ == "__main__":
    pipe_demo()
    with TemporaryDirectory(prefix="sample folder ") as tmp:
        for label, passing in (("失败样本", False), ("修复后", True)):
            result = run_check(Path(tmp), passing=passing)
            print(label + "退出码", result.returncode, "成功提示", "检查通过" in result.stdout)
