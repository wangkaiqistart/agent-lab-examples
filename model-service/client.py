"""用测试客户端发送真实 HTTP 请求结构，不需要任何外部账号。"""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient
from service import create_app


def provider(name, prompt):
    # 场景、风险值和模型名称都只属于这个实验。
    return '{"risk":"low"}'


def review(db_path):
    app = create_app(db_path, provider, identity="reader")
    request = json.loads(Path(__file__).with_name("request.json").read_text())
    with TestClient(app) as client:
        response = client.post(
            "/v1/chat/completions", headers={"X-Demo-User": "reader"}, json=request
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        print(review(Path(folder) / "ledger.db"))
