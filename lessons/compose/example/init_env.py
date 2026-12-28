"""在独立练习目录生成临时配置，拒绝覆盖已有文件。"""
import os
import secrets
from pathlib import Path

target = Path(__file__).with_name(".env")
password = secrets.token_hex(24)
try:
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
except FileExistsError:
    raise SystemExit(".env 已存在，已保留原文件") from None
with os.fdopen(fd, "w") as stream:
    stream.write(f"POSTGRES_PASSWORD={password}\n")
    stream.write(f"DATABASE_URL=postgresql+asyncpg://lab:{password}@db:5432/agent\n")
    stream.write("REDIS_URL=redis://redis:6379/0\nAPI_PORT=8000\n")
print("已在本机生成 .env，请与实验卷一起保留。")
