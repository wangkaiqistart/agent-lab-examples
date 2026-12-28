"""读真实文件，运行固定探针。这里只验证测试证据的时效性。"""

import subprocess
import sys
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


@dataclass(frozen=True)
class Evidence:
    scope: str
    before: str
    after: str
    status: str
    exit_code: int


def observe(path, scope, *, cancel=False, after_run=None):
    """运行前后各读一次真实文件，把内容摘要、退出状态和范围写到一条证据中。"""
    before = digest(path)
    # 这个探针只检查固定示例内容，绝不把目标文件当成可执行代码。
    check = 'import pathlib,sys;sys.exit(0 if pathlib.Path(sys.argv[1]).read_text().strip()=="fixed" else 1)'
    command = "import time; time.sleep(30)" if cancel else check
    with subprocess.Popen([sys.executable, "-I", "-c", command, str(path)]) as p:
        if cancel:
            p.terminate()
        try:
            code = p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            p.kill()
            code = p.wait()
            return Evidence(scope, before, digest(path), "timeout", code)
    if after_run:
        after_run()
    return Evidence(scope, before, digest(path), "cancelled" if cancel else "done", code)


def verdict(history, current, required):
    """新失败或取消不能被旧通过掩盖。
    即便测前测后相同，交付时仍要再比较当前内容。"""
    required = tuple(required)
    if not required:
        raise ValueError("缺少验收范围")
    latest = {record.scope: record for record in history}
    missing = []
    for scope in required:
        row = latest.get(scope)
        if (
            not row
            or row.status != "done"
            or row.exit_code != 0
            or not row.before == row.after == current
        ):
            missing.append(scope)
    return missing


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "fixture.txt"
        path.write_text("fixed")
        history = []
        for options in [
            {},
            {"cancel": True},
            {"after_run": lambda: path.write_text("fixed\n")},
            {},
        ]:
            history.append(observe(path, "边界", **options))
            print(history[-1].status, "缺项", verdict(history, digest(path), ["边界"]))
