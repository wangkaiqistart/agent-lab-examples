import codecs

events = [(1, "delta", "订"), (2, "delta", "单"), (3, "done", "")]

def send(cursor):
    return "".join(f"id: {i}\nevent: {kind}\ndata: {text}\n\n"
                   for i, kind, text in events if i > cursor).encode()

def receive(parts):
    decoder = codecs.getincrementaldecoder("utf-8")()
    buf = ""
    for part in parts:
        buf += decoder.decode(part)
        while "\n\n" in buf:
            frame, buf = buf.split("\n\n", 1)
            yield dict(line.split(": ", 1) for line in frame.splitlines())
    if buf + decoder.decode(b"", final=True):
        raise ValueError("事件未结束")

body = send(1)
for i in range(len(body) + 1):
    rows = list(receive([body[:i], body[i:]]))
    assert [int(r["id"]) for r in rows] == [2, 3]
    assert rows[-1]["event"] == "done" and "订" + rows[0]["data"] == "订单"
after_last = send(3)
assert after_last == b""
try:
    list(receive([body[:-1]]))
except ValueError:
    pass
else:
    raise AssertionError("残缺的 done 不能结束任务")
print("补发 [2, 3]，合并得到 订单")
