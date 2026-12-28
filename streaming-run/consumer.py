"""消费实验的 SSE 子集。事件号连续，数据是 JSON，支持 LF 和 CRLF。"""

import codecs
import json


def decode(chunks, last=-1):
    decoder = codecs.getincrementaldecoder("utf-8")()
    text = ""
    parts = []
    for data in chunks:
        text += decoder.decode(data)
        while "\n" in text:
            raw, text = text.split("\n", 1)
            line = raw.removesuffix("\r")
            if line.startswith(":"):
                continue
            if line:
                parts.append(line)
                continue
            if not parts:
                continue
            fields = {}
            content = []
            for item in parts:
                key, _, value = item.partition(":")
                value = value.removeprefix(" ")
                if key == "data":
                    content.append(value)
                else:
                    fields[key] = value
            parts.clear()
            if not content:
                continue
            seq = int(fields["id"])
            if seq <= last:
                continue
            if seq != last + 1:
                raise ValueError("事件缺失，需要重新同步")
            yield {"seq": seq, "kind": fields["event"], "data": json.loads("\n".join(content))}
            last = seq
    text += decoder.decode(b"", final=True)
    if text or parts:
        raise EOFError("事件尚未收齐，请从已确认的序号重连")


if __name__ == "__main__":
    from frames import encode_sse

    sample = {"seq": 0, "kind": "text.delta", "data": {"text": "北京\n晴"}}
    raw = encode_sse(sample).encode()
    print(list(decode(bytes([byte]) for byte in raw)))
