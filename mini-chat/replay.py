"""在进程内比较两种接口。真实回环连接另用 check_http.py。"""

import json
from pathlib import Path

from app import app
from fastapi.testclient import TestClient


def compare():
    # 同一份请求避免因输入不同产生假差异，固定回声便于直接比较。
    payload = json.loads(Path(__file__).with_name("question.json").read_text(encoding="utf-8"))
    with TestClient(app) as client:
        single = client.post("/chat", json=payload)
        streamed = client.post("/chat/stream", json=payload)
        single.raise_for_status()
        streamed.raise_for_status()
        frames = streamed.text.strip().split("\n\n")
        pieces = [json.loads(row.splitlines()[1][6:]) for row in frames]
        assert frames[-1].startswith("event: done\n")
        assert pieces[-1]["sent"] == len(pieces) - 1
        text = "".join(row["text"] for row in pieces[:-1])
        assert text == single.json()["content"]
        print(text, "分段", len(pieces) - 1, "普通响应与流式拼接一致")


if __name__ == "__main__":
    compare()
