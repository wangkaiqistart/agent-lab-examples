from dataclasses import dataclass

from jinja2 import Environment, StrictUndefined

env = Environment(
    undefined=StrictUndefined,
    autoescape=False,
    trim_blocks=True,
    lstrip_blocks=True,
)

@dataclass(frozen=True)
class PromptContext:
    task: str
    workspace_summary: str
    constraints: tuple[str, ...]

def render_system_prompt(template_text: str, context: PromptContext) -> str:
    template = env.from_string(template_text)
    rendered = template.render(
        task=context.task,
        workspace_summary=context.workspace_summary,
        constraints=context.constraints,
    )

    if not rendered.strip():
        raise ValueError("rendered prompt is empty")

    return rendered

import hashlib
import json
from jsonschema import Draft202012Validator
from pydantic import BaseModel
from contracts import Message, GenerationConfig

class PromptBundle(BaseModel):
    name: str
    version: str
    system_template: str
    input_schema: dict
    output_schema: dict | None
    examples: list[dict]
    default_model: str
    generation: GenerationConfig
    @property
    def content_hash(self) -> str:
        body = json.dumps(self.model_dump(mode="json"), ensure_ascii=False,
                          sort_keys=True, separators=(",", ":"), allow_nan=False)
        return hashlib.sha256(body.encode()).hexdigest()

class PromptRegistry:
    def __init__(self):
        self.versions = {}
        self.active = {}

    def register(self, bundle: PromptBundle, *, activate=False):
        key = (bundle.name, bundle.version)
        if key in self.versions:
            raise ValueError("版本已经登记")
        Draft202012Validator.check_schema(bundle.input_schema)
        if bundle.output_schema is not None:
            Draft202012Validator.check_schema(bundle.output_schema)
        self.versions[key] = bundle.model_copy(deep=True)
        if activate:
            self.active[bundle.name] = bundle.version

    def get(self, name: str, version: str | None = None) -> PromptBundle:
        selected = self.active[name] if version is None else version
        return self.versions[name, selected].model_copy(deep=True)

    def render(self, bundle: PromptBundle, variables: dict) -> list[Message]:
        Draft202012Validator(bundle.input_schema).validate(variables)
        # 只把约定的渲染字段交给模板，用户原始任务单独放进 user 消息。
        system = env.from_string(bundle.system_template).render(
            language=variables["language"]
        )
        if not system.strip():
            raise ValueError("系统提示词为空")
        examples = [Message.model_validate(row) for row in bundle.examples]
        return [Message(role="system", content=system), *examples,
                Message(role="user", content=variables["task"])]
