import logging
import structlog

def public_fields(logger, method, row):
    fields = ("event", "level", "timestamp", "request_id", "method", "elapsed_ms",
              "status", "chunks", "models", "reason")
    return {key: row[key] for key in fields if key in row}

def setup_logging(level, development):
    logging.basicConfig(format="%(message)s", level=level)
    # 应用开启 DEBUG 时，不连带开启第三方客户端的请求详情。
    for name in ("openai", "httpx", "httpx2", "httpcore"):
        logging.getLogger(name).setLevel(logging.WARNING)
    renderer = structlog.dev.ConsoleRenderer(colors=False) if development else structlog.processors.JSONRenderer()
    structlog.configure(
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.make_filtering_bound_logger(getattr(logging, level)),
        processors=[structlog.contextvars.merge_contextvars,
                    structlog.processors.TimeStamper(fmt="iso"),
                    structlog.processors.add_log_level, public_fields, renderer],
    )
