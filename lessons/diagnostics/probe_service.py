import json
from unittest import TestCase

test = TestCase()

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
        test.assertEqual(probe(config, {**healthy, field: bad}), {"live": 200, "ready": 503})
for key in (None, 1, "", "  "):
    test.assertEqual(probe({**config, "model_key": key}, healthy)["ready"], 503)
try:
    probe({**config, "environment": "prod"}, healthy)
except ValueError:
    pass
else:
    raise AssertionError("未拒绝错误环境")
degraded = probe(config, {"db": True})
test.assertEqual(degraded, {"live": 200, "ready": 503})
record = log(req, config, degraded)
test.assertEqual(json.loads(record), {"request_id": "req-6", "env": "staging", "outcome": 503, "elapsed_ms": 17})
test.assertNotIn("私人正文", record)
test.assertNotIn("fixture-only", record)
for env in ("development", "staging", "production"):
    test.assertEqual(probe({**config, "environment": env}, healthy), {"live": 200, "ready": 200})
print(record)
print("存活 200｜未就绪 503｜恢复 200｜日志无原文")
