from hashlib import sha256
import json

from jinja2 import StrictUndefined
from jinja2.sandbox import SandboxedEnvironment
from jsonschema import Draft202012Validator

from contracts import Contract, GenerationConfig, Label, Message

templates = SandboxedEnvironment(autoescape=False, undefined=StrictUndefined)


class PromptBundle(Contract):
    name: Label
    version: Label
    default_model: Label
    generation: GenerationConfig
    system_template: Label
    examples: list[dict]
    input_schema: dict
    output_schema: dict | None

    @property
    def content_hash(self):
        data = self.model_dump(mode="json", by_alias=True)
        canonical = json.dumps(data, sort_keys=True, separators=(",", ":"),
                               ensure_ascii=False, allow_nan=False)
        return sha256(canonical.encode("utf-8")).hexdigest()


def render_system_prompt(template_text, language):
    result = templates.from_string(template_text).render(language=language)
    if not result.strip():
        raise ValueError("系统指令不能为空")
    return result

class PromptRegistry:
    def __init__(self):
        self._entries = {}
        self._defaults = {}

    def register(self, bundle, *, activate=False):
        key = bundle.name, bundle.version
        if key in self._entries:
            raise ValueError("不能覆盖已登记的版本")
        for schema in (bundle.input_schema, bundle.output_schema):
            if schema is not None:
                Draft202012Validator.check_schema(schema)
        self._entries[key] = bundle.model_copy(deep=True)
        if activate:
            self._defaults[bundle.name] = bundle.version

    def get(self, name, version=None):
        if version is None:
            version = self._defaults[name]
        return self._entries[name, version].model_copy(deep=True)

    def render(self, bundle, variables):
        Draft202012Validator(bundle.input_schema).validate(variables)
        instruction = render_system_prompt(bundle.system_template, variables["language"])
        rows = [Message(role="system", content=instruction)]
        rows.extend(Message.model_validate(item) for item in bundle.examples)
        rows.append(Message(role="user", content=variables["task"]))
        return rows
