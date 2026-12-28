"""连接本机 Uvicorn，验证普通响应、SSE 分帧、草稿和输入拒绝。"""

import json
import sys
from http.client import HTTPConnection
from time import perf_counter


def check_frames(frames, expected):
    """按本例两段输出的约定，分别校验顺序、序号、完成帧和正文。"""
    assert [kind for kind, _ in frames] == ["delta", "delta", "done"]
    assert [item["seq"] for kind, item in frames if kind == "delta"] == [1, 2]
    assert frames[-1][1]["sent"] == 2
    text = "".join(item["text"] for event, item in frames if event == "delta")
    assert text == expected


def main(port: int):
    client = HTTPConnection("127.0.0.1", port, timeout=5)
    payload = {"messages": [{"role": "user", "content": "周五发版吗"}]}

    def request(method, path, body=None, expected=200):
        raw = json.dumps(body, ensure_ascii=False).encode() if body else None
        client.request(method, path, body=raw, headers={"Content-Type": "application/json"})
        response = client.getresponse()
        assert response.status == expected, (path, response.status)
        assert response.getheader("X-Request-ID")
        return response

    try:
        assert json.load(request("GET", "/health/ready"))["mode"] == "local-demo"
        assert json.load(request("GET", "/models"))["models"] == ["echo", "brief"]
        key = json.load(request("POST", "/drafts", payload, 201))["id"]
        path = "/drafts/" + key
        assert json.load(request("GET", path))["messages"] == payload["messages"]
        assert (
            json.load(request("PUT", path, {**payload, "model": "brief"}))["model"] == "brief"
        )
        request("DELETE", path, expected=204).read()
        request("GET", path, expected=404).read()
        request("POST", "/chat/stream", {"messages": []}, 422).read()
        full = json.load(request("POST", "/chat", payload))
        start = perf_counter()
        stream = request("POST", "/chat/stream", payload)
        assert stream.getheader("Content-Type").startswith("text/event-stream")
        frames = []
        while line := stream.readline():
            # 这个服务约定每个事件恰有一行 event、一行 JSON data 和一个空行。
            assert line.startswith(b"event: ")
            kind = line.decode().strip().removeprefix("event: ")
            data = stream.readline().decode()
            assert data.startswith("data: ") and stream.readline() == b"\n"
            frames.append((kind, json.loads(data[6:])))
            print(f"{(perf_counter() - start) * 1000:7.1f} ms  {kind}")
        assert full["content"] == "回声：周五发版吗"
        check_frames(frames, full["content"])
        print("本机 HTTP 检查通过，完整回答与分段拼接相同。")
    finally:
        client.close()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("请启用断言，不要使用 -O")
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8765)
