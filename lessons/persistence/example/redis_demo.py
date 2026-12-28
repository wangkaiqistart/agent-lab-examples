from hashlib import sha256
import json
import os
from uuid import uuid4

from redis import Redis


def chat_with_cache(cache, scope, user, model, messages, ask, ttl=3600):
    data = json.dumps([user, model, "v1", messages], ensure_ascii=False, sort_keys=True)
    key = scope + ":" + sha256(data.encode()).hexdigest()
    cache.hincrby(scope, "total_requests", 1)
    body = cache.get(key)
    if body is not None:
        cache.hincrby(scope, "cache_hits", 1)
        return body
    body = ask(messages)
    if not isinstance(body, str) or not body.strip():
        raise ValueError("无有效答复")
    cache.set(key, body, ex=ttl)
    return body


def rate_limit(cache, key, now, window=10, limit=5):
    # 用 Redis 脚本串行处理计数与写入，避免两个请求同时抢到最后一个名额。
    return bool(cache.eval("""
        local now, span = tonumber(ARGV[1]), tonumber(ARGV[2])
        redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', now-span)
        if redis.call('ZCARD', KEYS[1]) >= tonumber(ARGV[3]) then return 0 end
        redis.call('ZADD', KEYS[1], now, ARGV[4])
        redis.call('EXPIRE', KEYS[1], span)
        return 1
    """, 1, key, now, window, limit, uuid4().hex))


def demo(cache, prefix):
    calls = []
    def ask(items):
        calls.append(items)
        return "用函数包装另一个函数"

    questions = ["装饰器怎么用？", "怎样写装饰器？", "装饰器怎么用？"]
    for question in questions:
        chat_with_cache(cache, prefix, "u1", "demo", [{"role": "user", "content": question}], ask)
    assert len(calls) == 2
    assert cache.hmget(prefix, "total_requests", "cache_hits") == ["3", "1"]
    chat_with_cache(cache, prefix, "u2", "demo", calls[0], ask)
    assert len(calls) == 3

    queue = prefix + ":jobs"
    cache.rpush(queue, "A", "B")
    assert cache.llen(queue) == 2
    assert [cache.lpop(queue) for _ in range(3)] == ["A", "B", None]
    bucket = prefix + ":window"
    assert sum(rate_limit(cache, bucket, 100) for _ in range(15)) == 5
    assert not rate_limit(cache, bucket, 109)
    assert rate_limit(cache, bucket, 110)
    print("前三问调用 2 次、命中 1 次，换用户重新调用。任务 A 先出，10 秒窗口放行 5 次。")


if __name__ == "__main__":
    # 只连接指定的本机练习端口，样本使用独立前缀，回收时不影响其他键。
    with Redis(host="127.0.0.1", port=int(os.environ["LAB_REDIS_PORT"]),
               decode_responses=True, socket_timeout=3) as cache:
        prefix = "demo:" + uuid4().hex
        try:
            demo(cache, prefix)
        finally:
            keys = list(cache.scan_iter(match=prefix + ":*"))
            cache.delete(prefix, *keys)
