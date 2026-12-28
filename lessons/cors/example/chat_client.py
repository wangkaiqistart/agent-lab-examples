import httpx
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    openai_api_key: SecretStr = Field(min_length=1)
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
        payload = response.json()
        choices = payload.get("choices") if isinstance(payload, dict) else None
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            raise ValueError("缺少有效的候选回答")
        if choices[0].get("finish_reason") != "stop":
            raise ValueError("未取得正常结束的文本")
        message = choices[0].get("message")
        if not isinstance(message, dict):
            raise ValueError("消息结构异常")
        text = message.get("content")
        if (message.get("tool_calls") or message.get("refusal")
                or message.get("function_call") is not None
                or not isinstance(text, str) or not text.strip()):
            raise ValueError("没有可交付的文本")
        return text

    @property
    def masked_key(self):
        return "已配置" if self.settings.openai_api_key.get_secret_value() else "未配置"
