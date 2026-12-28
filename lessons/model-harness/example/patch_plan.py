import json
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator

from model_call import ModelRequest, call_with_policy
from protocols import FakeDeepSeek, FakeOpenAIResponses, chat, responses

FILES = ("src/login.py", "tests/test_login.py")
PlanReason = Annotated[str, Field(min_length=1, max_length=500)]


class PatchPlan(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", strict=True)
    action: Literal["edit", "ask_user", "finish"]
    file_path: str | None = Field(default=None, validate_default=True)
    reason: PlanReason
    risk: Literal["low", "medium", "high"]

    @field_validator("file_path")
    @classmethod
    def check_path(cls, path, info: ValidationInfo):
        if info.data.get("action") == "edit" and not path:
            raise ValueError("编辑建议必须指定文件")
        if path is not None and path not in FILES:
            raise ValueError("路径必须来自本次提供的文件清单")
        return path


def propose(provider, problem, summary, snippet, **policy):
    task = json.dumps(
        {"problem": problem, "summary": summary, "files": FILES, "snippet": snippet},
        ensure_ascii=False,
    )
    request = ModelRequest(
        rules="只返回修改计划 JSON。action 选 edit、ask_user 或 finish。"
        "edit 时 file_path 必须来自 files，其他情况可省略。"
        "reason 写 1 到 500 字，risk 选 low、medium 或 high。",
        task=task,
    )
    return call_with_policy(provider, request, PatchPlan, **policy)


if __name__ == "__main__":
    case = (
        "登录请求缺少密码字段时返回了 500",
        "Python 登录服务，仅测试了登录成功",
        'password = payload.get("password")\npassword.strip()',
    )
    plan = {"action": "edit", "reason": "补充缺失密码的失败用例", "risk": "low"}
    fixed = dict(plan, file_path="tests/test_login.py")
    for adapter, reply in [(FakeDeepSeek, chat), (FakeOpenAIResponses, responses)]:
        run = propose(adapter(reply(plan), reply(fixed, request_id="fixed-2")), *case)
        assert len(run.history) == 2 and run.value.file_path == fixed["file_path"]
        print(adapter.__name__, "补齐路径，建议编辑", run.value.file_path)
