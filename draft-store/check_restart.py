"""在两个独立的 Uvicorn 进程之间，只保留同一份临时 SQLite 文件。"""

import json
import multiprocessing
import socket
import time
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn
from sqlalchemy import URL
from storage import create_app


def serve(listener, filename, stop):
    app = create_app(URL.create("sqlite", database=filename))
    config = uvicorn.Config(app, log_level="error", access_log=False)

    class Server(uvicorn.Server):
        async def on_tick(self, counter):
            return stop.is_set() or await super().on_tick(counter)

    Server(config).run(sockets=[listener])


def wait_ready(process, request):
    """启动时端口可能尚未可用。只重试只读探针，业务请求不在这个循环里。"""
    deadline = time.monotonic() + 15
    while process.is_alive():
        left = deadline - time.monotonic()
        if left <= 0:
            break
        try:
            reply = request("GET", "/health/ready", timeout=min(3, left))
        except (ConnectionRefusedError, TimeoutError):
            time.sleep(max(0, min(0.05, deadline - time.monotonic())))
            continue
        if reply != {"ready": True}:
            raise RuntimeError("就绪探针返回异常")
        if time.monotonic() <= deadline:
            return
        break
    raise RuntimeError("服务启动失败")


@contextmanager
def running(filename):
    context = multiprocessing.get_context("spawn")
    stop = context.Event()
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        process = context.Process(target=serve, args=(listener, filename, stop))
        process.start()
        try:

            def request(method, path, body=None, status=200, *, timeout=3):
                conn = HTTPConnection("127.0.0.1", port, timeout=timeout)
                try:
                    payload = json.dumps(body).encode() if body is not None else None
                    conn.request(method, path, payload, {"Content-Type": "application/json"})
                    result = conn.getresponse()
                    assert result.status == status, (path, result.status)
                    return json.load(result)
                finally:
                    conn.close()

            wait_ready(process, request)
            print("临时服务已就绪")
            yield request
        finally:
            stop.set()
            process.join(timeout=6)
            if process.is_alive():
                process.kill()
                process.join()
            assert process.exitcode == 0


def main():
    with TemporaryDirectory() as tmp:
        filename = str(Path(tmp) / "drafts.sqlite3")
        with running(filename) as request:
            key = request("POST", "/drafts", {"body": "周五"}, 201)["id"]
            path = "/drafts/" + key
            assert request("PUT", path, {"body": "周六", "revision": 1})["revision"] == 2
        with running(filename) as request:
            request("PUT", path, {"body": "周日", "revision": 1}, 409)
            assert request("GET", path) == {"body": "周六", "revision": 2}
            print("跨进程读回周六 v2，拒绝 v1 的覆盖请求。")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("请启用断言，不要使用 -O")
    main()
