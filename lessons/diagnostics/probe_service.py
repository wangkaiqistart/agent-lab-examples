import json

def probe(config, dependencies):
    if config.get("environment") not in ("development", "staging", "production"):
        raise ValueError("environment")
    key = config.get("model_key")
    ready = isinstance(key, str) and bool(key.strip()) and all(
        dependencies.get(k) is True for k in ("db", "model")
    )
    return {"live": 200, "ready": 200 if ready else 503}

def log(request, config, result):
    record = {"request_id": request["id"], "env": config["environment"],
              "outcome": result["ready"], "elapsed_ms": request["elapsed_ms"]}
    return json.dumps(record, ensure_ascii=False)

config = {"environment": "staging", "model_key": "fixture-only"}
req = {"id": "req-6", "elapsed_ms": 17, "message": "私人正文"}
healthy = {"db": True, "model": True}
for field in healthy:
    for bad in (False, None, 1, "false", "error"):
        assert probe(config, {**healthy, field: bad}) == {"live": 200, "ready": 503}
for key in (None, 1, "", "  "):
    assert probe({**config, "model_key": key}, healthy)["ready"] == 503
try:
    probe({**config, "environment": "prod"}, healthy)
except ValueError:
    pass
else:
    raise AssertionError("未拒绝错误环境")
degraded = probe(config, {"db": True})
assert degraded == {"live": 200, "ready": 503}
record = log(req, config, degraded)
assert json.loads(record) == {"request_id": "req-6", "env": "staging", "outcome": 503, "elapsed_ms": 17}
assert "私人正文" not in record and "fixture-only" not in record
for env in ("development", "staging", "production"):
    assert probe({**config, "environment": env}, healthy) == {"live": 200, "ready": 200}
print(record)
print("存活 200｜未就绪 503｜恢复 200｜日志无原文")
