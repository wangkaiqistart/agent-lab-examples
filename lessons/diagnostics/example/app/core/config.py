from functools import lru_cache
from typing import Literal
from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)
    environment: Literal["development", "staging", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    app_version: str = "0.2.0"
    debug: bool = False
    probe_timeout: float = Field(default=2, gt=0, le=10)
    database_url: SecretStr
    redis_url: SecretStr
    llm_api_key: SecretStr | None = None  # 流式演示不调用真实模型

    @field_validator("database_url", "redis_url")
    @classmethod
    def nonblank(cls, value):
        if not value.get_secret_value().strip():
            raise ValueError("缺少依赖地址")
        return value

    @model_validator(mode="after")
    def check_debug(self):
        if self.environment != "development" and self.debug:
            raise ValueError("仅允许本机开发时调试")
        return self

@lru_cache
def get_settings():
    return Settings()
