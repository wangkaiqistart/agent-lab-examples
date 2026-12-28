"""FastAPI 结构化日志配置"""
import structlog
import logging

def setup_structlog(level: str = "INFO"):
    """配置结构化日志"""

    # 配置底层标准库 logging
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format="%(message)s",   # structlog 负责格式化，标准库只负责输出
    )

    # 配置 structlog
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_log_level,           # 添加日志级别
            structlog.stdlib.add_logger_name,         # 添加 logger 名称
            structlog.processors.TimeStamper(fmt="iso"),  # 添加 ISO 时间戳
            structlog.dev.ConsoleRenderer() if level == "DEBUG"
            else structlog.processors.JSONRenderer(), # 生产环境输出 JSON
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
