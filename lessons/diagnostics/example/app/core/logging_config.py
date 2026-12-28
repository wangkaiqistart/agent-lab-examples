import hashlib
import logging
import time
from uuid import uuid4
import structlog
from starlette.datastructures import Headers, MutableHeaders

# 只保留这个服务自己定义的字段，不展开请求、完整异常或配置。
ALLOWED = {"event", "request_id", "external_ref", "environment", "method",
           "status", "elapsed_ms", "sent", "level", "timestamp"}

def keep_fields(logger, method, fields):
    return {k: v for k, v in fields.items() if k in ALLOWED}

def build_log(settings, stream=None):
    output = logging.Logger("agent.events", level=settings.log_level)
    output.addHandler(logging.StreamHandler(stream))
    renderer = (structlog.dev.ConsoleRenderer(colors=False)
                if settings.environment == "development" else structlog.processors.JSONRenderer())
    return structlog.wrap_logger(
        output, wrapper_class=structlog.stdlib.BoundLogger,
        processors=[structlog.stdlib.add_log_level, structlog.processors.TimeStamper(fmt="iso"),
                    keep_fields, renderer],
    ).bind(environment=settings.environment)

class RequestLog:
    def __init__(self, app, log):
        self.app = app
        self.log = log

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        started = time.perf_counter()
        local_id = uuid4().hex
        log = self.log.bind(request_id=local_id)
        upstream = Headers(scope=scope).get("x-request-id", "")
        if 0 < len(upstream) <= 128:
            digest = hashlib.sha256(upstream.encode()).hexdigest()[:16]
            log = log.bind(external_ref=digest)

        def record(event, priority="info", **fields):
            elapsed = (time.perf_counter() - started) * 1000
            getattr(log, priority)(event, elapsed_ms=round(elapsed, 3), **fields)

        scope.setdefault("state", {})["record"] = record
        record("request.received", method=scope["method"])

        async def send_response(message):
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message)["X-Request-ID"] = local_id
                record("response.headers_ready", status=message["status"])
            await send(message)

        await self.app(scope, receive, send_response)
