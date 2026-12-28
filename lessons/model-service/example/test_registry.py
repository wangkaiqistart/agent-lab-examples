from jinja2 import UndefinedError
from jsonschema import ValidationError
from pydantic import ValidationError as InvalidRequest

from contracts import CallContext, GenerationConfig, Message, ModelRequest, ResponseFormat
from prompts import PromptBundle, PromptRegistry


def bundle(version, template):
    return PromptBundle(
        name="review", version=version, system_template=template,
        default_model="agent-default", generation=GenerationConfig(max_output_tokens=256),
        examples=[], output_schema=None,
        input_schema={
            "type": "object", "additionalProperties": False,
            "properties": {
                "task": {"type": "string", "pattern": r"\S"},
                "language": {"enum": ["Python", "TypeScript"]},
            },
            "required": ["task", "language"],
        },
    )


def rejects(error, run):
    try:
        run()
    except error:
        return
    raise AssertionError("预期的拒绝没有发生")


registry = PromptRegistry()
v1 = bundle("v1", "检查 {{ language }} 代码。")
registry.register(v1, activate=True)
frozen = registry.get("review")
registry.register(bundle("v2", "只报告 {{ language }} 的可验证风险。"), activate=True)
assert registry.get("review").version == "v2"
assert registry.get("review", "v1").content_hash == frozen.content_hash
v1.examples.append({"role": "user", "content": "外部修改"})
another = registry.get("review", "v1")
another.examples.append({"role": "assistant", "content": "本次改动"})
assert not registry.get("review", "v1").examples
assert another.content_hash != frozen.content_hash

data = {"language": "Python", "task": "检查除法"}
messages = registry.render(frozen, data)
assert [m.content for m in messages] == ["检查 Python 代码。", "检查除法"]
rejects(KeyError, lambda: registry.get("review", "v3"))
rejects(ValueError, lambda: registry.register(frozen))
rejects(ValidationError, lambda: registry.render(frozen, {"task": "缺少语言"}))
rejects(ValidationError, lambda: registry.render(frozen, dict(data, task="  ")))
rejects(UndefinedError, lambda: registry.render(bundle("bad", "{{ missing }}"), data))

context = CallContext(tenant_id="demo", trace_id="T8")
request = ModelRequest(context=context, messages=messages,
                       prompt_name=frozen.name, prompt_version=frozen.version,
                       model=frozen.default_model, generation=frozen.generation)
assert request.prompt_version == "v1" and request.generation.max_output_tokens == 256
rejects(InvalidRequest, lambda: ResponseFormat(type="json_schema"))
rejects(InvalidRequest, lambda: GenerationConfig(temperature=True))
rejects(InvalidRequest, lambda: Message(role="tool", content="只读结果"))
rejects(InvalidRequest, lambda: ModelRequest(context=context, messages=messages,
                                             prompt_name="review"))
print("默认版本 v2，当前运行仍用 v1，模板与请求校验通过")
