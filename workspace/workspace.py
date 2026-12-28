"""只运行仓库自带脚本。工作目录便于回收，不能限制不受信任代码的系统权限。"""

import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def read_report(root):
    """只检查固定文件，拒绝链接、过大的报告和不符合约定的内容。
    成功退出不能代替这次回读。"""
    path = root / "report.json"
    if path.is_symlink() or not path.is_file():
        return "missing"
    if path.stat().st_size > 4096:
        return "oversize"
    try:
        result = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    except (ValueError, OSError):
        return "invalid"
    if (
        not isinstance(result, dict)
        or set(result) != {"passed"}
        or result["passed"] is not True
    ):
        return "invalid"
    return "accepted"


def execute(mode):
    """只接受预设模式，运行经过审阅的脚本。
    子进程的成功只写入执行结果，不提前宣布交付。"""
    if mode not in ("ok", "skip", "malformed", "fail"):
        raise ValueError("未登记的测试条件")
    result = {"exit": None, "export": "not_run", "removed": False}
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        worker = Path(__file__).with_name("worker.py").resolve()
        # 不提供任意命令或输入文件入口。超时进程由 subprocess.run 回收。
        try:
            proc = subprocess.run(
                [sys.executable, "-I", str(worker), mode],
                cwd=root,
                timeout=10,
                capture_output=True,
            )
        except subprocess.TimeoutExpired:
            result["export"] = "timeout"
        else:
            result["exit"] = proc.returncode
            if not proc.returncode:
                result["export"] = read_report(root)
    result["removed"] = not root.exists()
    return result


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("报告字段重复")
    return result


if __name__ == "__main__":
    for mode in ("ok", "skip", "malformed", "fail"):
        print(mode, execute(mode))
