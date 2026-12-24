import asyncio
import subprocess
import sys
import tempfile
import time
from pathlib import Path


async def run_python_in_sandbox(code: str, timeout_sec: int = 3) -> dict:
    """在临时目录中执行一段 Python 代码，并返回最小结构化结果。"""

    # 临时目录无法阻止脚本访问宿主。这里仅选择预先审过的两段常量，
    # 不把任意模型文本交给解释器，真实隔离和资源治理超出本例。
    programs = {"print(12 * 12)": "print(12 * 12)", "print(1 / 0)": "print(1 / 0)"}
    if not isinstance(code, str) or code not in programs:
        return {
            "ok": False,
            "stdout": "",
            "stderr": "",
            "error_type": "not_allowed",
            "error_message": "仅允许两个固定样本",
            "exit_code": None,
        }
    program = programs[code]

    def _run() -> dict:
        start = time.perf_counter()

        with tempfile.TemporaryDirectory() as tmpdir:
            script_path = Path(tmpdir) / "main.py"
            script_path.write_text(program, encoding="utf-8")

            try:
                proc = subprocess.run(
                    [sys.executable, str(script_path)],
                    cwd=tmpdir,
                    capture_output=True,
                    text=True,
                    timeout=timeout_sec,
                    env={"PYTHONIOENCODING": "utf-8"},
                )
                duration_ms = int((time.perf_counter() - start) * 1000)
                stderr = proc.stderr.strip()
                if proc.returncode == 0:
                    error_type = None
                    error_message = ""
                elif "SyntaxError" in stderr:
                    error_type = "syntax_error"
                    error_message = "Python 代码存在语法错误。"
                else:
                    error_type = "runtime_error"
                    error_message = "Python 代码运行时抛出了异常。"
                return {
                    "ok": proc.returncode == 0,
                    "exit_code": proc.returncode,
                    "stdout": proc.stdout,
                    "stderr": proc.stderr,
                    "error_type": error_type,
                    "error_message": error_message,
                    "duration_ms": duration_ms,
                    "sandbox": {
                        "cwd": tmpdir,
                        "timeout_sec": timeout_sec,
                    },
                }
            except subprocess.TimeoutExpired:
                duration_ms = int((time.perf_counter() - start) * 1000)
                return {
                    "ok": False,
                    "exit_code": None,
                    "stdout": "",
                    "stderr": f"Execution timed out after {timeout_sec}s",
                    "error_type": "timeout",
                    "error_message": f"Python 代码执行超时，超过 {timeout_sec} 秒仍未结束。",
                    "duration_ms": duration_ms,
                    "sandbox": {
                        "cwd": tmpdir,
                        "timeout_sec": timeout_sec,
                    },
                }

    return await asyncio.to_thread(_run)
