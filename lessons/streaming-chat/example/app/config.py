from functools import lru_cache
from typing import Literal
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# 顺序决定两个在线适配器都启用时的默认别名。
PROVIDERS = ("deepseek", "openai")

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", hide_input_in_errors=True, extra="ignore")
    app_name: str = "Agent Lab Chat"
    app_version: str = "0.2.0"
    environment: Literal["development", "staging", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    chat_demo: bool = True
    request_timeout: float = Field(default=60, gt=0, allow_inf_nan=False)
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_api_key: SecretStr = SecretStr("")
    deepseek_model: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_api_key: SecretStr = SecretStr("")
    openai_model: str = ""

    @property
    def is_development(self):
        return self.environment == "development"

    @property
    def available_models(self):
        """只列公开字段。演示模式下，即使外部已配模型也不创建在线客户端。"""
        if self.chat_demo:
            return [dict(id="demo", name="offline", provider="local", description="本机固定回复")]
        items = []
        for alias in PROVIDERS:
            name = getattr(self, alias + "_model").strip()
            address = getattr(self, alias + "_base_url").strip()
            key = getattr(self, alias + "_api_key").get_secret_value().strip()
            if name and address and key:
                items.append(dict(id=alias, name=name, provider=alias, description="已配置，尚未探测"))
        return items

@lru_cache
def get_settings():
    return Settings()
