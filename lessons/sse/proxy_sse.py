import codecs
import re

def proxy(parts):
    decoder = codecs.getincrementaldecoder("utf-8")()
    pending = ""
    for part in parts:
        pending += decoder.decode(part)
        while match := re.search(r"\r?\n\r?\n", pending):
            frame, pending = pending[:match.start()], pending[match.end():]
            lines = [
                s[5:].removeprefix(" ")
                for s in re.split(r"\r?\n", frame) if s.startswith("data:")
            ]
            if not lines:
                continue
            value = "\n".join(lines)
            if value == "[DONE]":
                return
            yield value
    decoder.decode(b"", final=True)
    raise EOFError("upstream incomplete")

wire = "data: 北\r\n\r\ndata: 京\n\ndata: [DONE]\n\n".encode()
for cut in range(len(wire) + 1):
    parts = list(proxy([wire[:cut], wire[cut:]]))
    assert parts == ["北", "京"]
multiline = list(proxy([b"data: A\ndata: B\n\ndata: [DONE]\n\n"]))
assert multiline == ["A\nB"]
try:
    list(proxy([wire[:-1]]))
except EOFError:
    print("任意拆包结果一致｜正文 北京｜中断未记成功")
else:
    raise AssertionError("漏报中断")
