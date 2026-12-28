import json

def probe(config, dependencies):
    if config.get("environment") not in {"dev", "stage", "prod"}:
        raise ValueError("environment")
    key = config.get("model_key")
    ready = isinstance(key, str) and bool(key.strip()) and all(
        dependencies.get(k) is True for k in ("db", "model")
    )
    return {"live": 200, "ready": 200 if ready else 503}

def log(request, config, result):
    fields = {"request_id": request["id"], "env": config["environment"],
              "outcome": result["ready"], "elapsed_ms": request["elapsed_ms"]}
    return json.dumps(fields, ensure_ascii=False)

config = {"environment": "dev", "model_key": "fixture-only"}
req = {"id": "req-6", "elapsed_ms": 17, "message": "私人正文"}
degraded = probe(config, {"db": True, "model": False})
record = log(req, config, degraded)
assert degraded == {"live": 200, "ready": 503}
assert "私人正文" not in record and "fixture-only" not in record
for bad in [False, "false", "error", None, 1]:
    assert probe(config, {"db": True, "model": bad})["ready"] == 503
assert probe(config, {"db": True, "model": True})["ready"] == 200
print(record)
print("存活 200｜未就绪 503｜恢复 200｜日志无原文")
