from functools import lru_cache
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_name: str = "AI Chat API"
    app_version: str = "0.1.0"
    environment: str = "development"
    log_level: str = "INFO"
    request_timeout: int = Field(60, gt=0)
    chat_demo: bool = True
    deepseek_api_key: SecretStr = SecretStr("")
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = ""
    openai_api_key: SecretStr = SecretStr("")
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = ""

    @property
    def is_development(self):
        return self.environment == "development"

    @property
    def available_models(self):
        if self.chat_demo:
            return [{"id": "demo", "name": "offline", "provider": "local",
                     "description": "本机固定回复，不发起模型请求"}]
        result = []
        for provider in ("deepseek", "openai"):
            name = getattr(self, f"{provider}_model")
            key = getattr(self, f"{provider}_api_key").get_secret_value()
            if name and key:
                result.append({"id": provider, "name": name, "provider": provider,
                               "description": "已配置，连通性由实际请求确认"})
        return result

@lru_cache
def get_settings():
    return Settings()
