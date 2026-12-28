import httpx
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    openai_api_key: SecretStr
    temperature: float = Field(default=0.7, ge=0, le=2)
    timeout: float = Field(default=30, gt=0)

class ChatClient:
    def __init__(self, client: httpx.Client, settings: Settings | None = None):
        self.client = client
        self.settings = settings or Settings()

    def chat(self, message: str, model: str) -> str:
        response = self.client.post(
            "/v1/chat/completions",
            headers={"Authorization": "Bearer " + self.settings.openai_api_key.get_secret_value()},
            json={"model": model, "messages": [{"role": "user", "content": message}],
                  "temperature": self.settings.temperature},
            timeout=self.settings.timeout,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]

    @property
    def masked_key(self):
        return "已配置" if self.settings.openai_api_key.get_secret_value() else "未配置"
