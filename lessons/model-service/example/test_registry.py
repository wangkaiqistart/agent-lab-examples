from jsonschema import ValidationError
from jinja2 import UndefinedError
from prompts import GenerationConfig, PromptBundle, PromptRegistry

def bundle(version, template):
    return PromptBundle(
        name="review", version=version, system_template=template,
        input_schema={
            "type": "object", "additionalProperties": False,
            "properties": {"task": {"type": "string", "minLength": 1},
                           "language": {"enum": ["Python", "TypeScript"]}},
            "required": ["task", "language"],
        },
        examples=[], output_schema=None, default_model="agent-default",
        generation=GenerationConfig(max_output_tokens=256),
    )

def rejects(error, run):
    try:
        run()
    except error:
        return
    raise AssertionError("未拦截异常输入")

registry = PromptRegistry()
v1 = bundle("v1", "检查 {{ language }} 代码。")
registry.register(v1, activate=True)
frozen = registry.get("review")
registry.register(bundle("v2", "只报告 {{ language }} 的可验证风险。"), activate=True)
assert registry.get("review").version == "v2"
assert registry.get("review", "v1").content_hash == frozen.content_hash
v1.examples.append({"role": "user", "content": "外部修改"})
assert not registry.get("review", "v1").examples

data = {"language": "Python", "task": "检查除法"}
system, user = registry.render(frozen, data)
assert system.content == "检查 Python 代码。" and user.content == data["task"]
rejects(KeyError, lambda: registry.get("review", "v3"))
rejects(ValueError, lambda: registry.register(frozen))
rejects(ValidationError, lambda: registry.render(frozen, {"task": "缺少语言"}))
rejects(UndefinedError, lambda: registry.render(bundle("bad", "{{ missing }}"), data))
print("默认版本 v2，当前运行仍用 v1，四种异常被拦截")
