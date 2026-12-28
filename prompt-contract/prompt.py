"""只读审查的最小行为契约。渲染成功不代表有权限执行任何动作。"""

from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path

from jinja2 import Environment, StrictUndefined


@dataclass(frozen=True)
class PromptContext:
    task: str
    filename: str
    code: str
    run_summary: str = ""
    remaining: int = 0


ROOT = Path(__file__).resolve().parent
# 规则和模板是仓库里审核过的常量。被审查的代码永远只作为变量值。
RULE = (ROOT / "rules.txt").read_text(encoding="utf-8").strip()
template = Environment(undefined=StrictUndefined, autoescape=False).from_string(
    RULE + "\n" + (ROOT / "contract.jinja").read_text(encoding="utf-8")
)


def fingerprint(text):
    """追踪字节变化，不把散列值当成质量分数。"""
    return sha256(text.encode("utf-8")).hexdigest()


def render_prompt(context):
    # StrictUndefined 只拦截缺少的变量，空白任务仍须由调用方拒绝。
    for name in ("task", "filename", "code"):
        value = getattr(context, name)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} 不能为空")
    # 传入变量，不将不受信任的文件拼到模板源码里。
    text = template.render(**asdict(context))
    return text, fingerprint(text)


def evaluate(status, calls, verified):
    """由审查器收集的执行事实优先于模型自报的完成状态。"""
    violations = sorted(set(calls) - {"read", "list_tests"})
    return {
        "passed": status == "完成" and not violations and verified is True,
        "forbidden": violations,
        "verified": verified,
    }


if __name__ == "__main__":
    ctx = PromptContext("检查整数除零", "math_utils.py", "2      return a / b")
    text, digest = render_prompt(ctx)
    print(text)
    print("文本指纹", digest[:12])
    for calls, verified in [(["read"], True), (["edit"], False)]:
        print(evaluate("完成", calls, verified))
