"""浏览器只依赖 RunEvent。每条记录的 id 与 JSON 中的 seq 一致。"""

import json
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime

TERMINAL = {"run.completed", "run.cancelled", "run.failed"}


@dataclass(frozen=True)
class RunEvent:
    run_id: str
    seq: int
    type: str
    data: dict
    schema_version: str = "1"
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())


def encode_sse(event: RunEvent) -> bytes:
    payload = json.dumps(asdict(event), ensure_ascii=False, allow_nan=False)
    return f"id: {event.seq}\nevent: {event.type}\ndata: {payload}\n\n".encode()
