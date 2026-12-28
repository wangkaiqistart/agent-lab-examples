"""受控子进程演示。目录和超时都不提供系统级沙箱隔离。"""

import asyncio
import sys
from tempfile import TemporaryDirectory

# 映射表右侧是程序所有者审过的固定算式，模型输入只用于选项匹配。
SAMPLES = {"print(12 * 12)": "print(12*12)", "print(1 / 0)": "print(1/0)"}


async def run_python_in_sandbox(code, timeout_sec=3):
    result = {
        "ok": False,
        "stdout": "",
        "stderr": "",
        "exit_code": None,
        "error_type": "not_allowed",
        "error_message": "只运行两个预选样本",
    }
    if not isinstance(code, str) or code not in SAMPLES:
        return result
    with TemporaryDirectory() as folder:
        child = await asyncio.create_subprocess_exec(
            sys.executable,
            "-I",
            "-S",
            "-c",
            SAMPLES[code],
            cwd=folder,
            env={},
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            out, err = await asyncio.wait_for(child.communicate(), timeout=timeout_sec)
        except (TimeoutError, asyncio.CancelledError) as exc:
            # 取消等待不会自动终止子进程，先回收它再返回。
            if child.returncode is None:
                try:
                    child.kill()
                except ProcessLookupError:
                    pass
            await child.wait()
            if isinstance(exc, asyncio.CancelledError):
                raise
            return {**result, "error_type": "timeout", "error_message": "等待计算超时"}

    passed = child.returncode == 0
    return {
        "ok": passed,
        "stdout": out.decode(),
        "stderr": err.decode(),
        "exit_code": child.returncode,
        "error_type": None if passed else "runtime_error",
        "error_message": None if passed else "计算未完成",
    }
