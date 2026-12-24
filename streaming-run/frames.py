"""编码本站使用的事件子集。数据时间和任务时间在不同位置采集。"""

import json


def encode_sse(event):
    """消息先做 JSON 编码，换行属于字符串内容。
    最后的空行才标识这条 SSE 事件已经结束。"""
    data = json.dumps(event["data"], ensure_ascii=False, separators=(",", ":"))
    return f"id: {event['seq']}\nevent: {event['kind']}\ndata: {data}\n\n"


def latency(samples):
    """输入自请求开始的相对秒数。首包是角色时不能将它算作首字。"""
    rows = list(samples)
    return {
        "first_event": rows[0][0] if rows else None,
        "first_text": next((t for t, d in rows if d.get("text")), None),
        "total_seconds": rows[-1][0] if rows else None,
    }
