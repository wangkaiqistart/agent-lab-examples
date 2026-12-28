from datetime import datetime
from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class Agent(Base):
    __tablename__ = "agents"
    # SQLite 默认可能重用已删除的最大编号。旧详情地址不应指向另一条配置。
    __table_args__ = {"sqlite_autoincrement": True}
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    model: Mapped[str] = mapped_column(String(50))
    temperature: Mapped[float]
    status: Mapped[str] = mapped_column(default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class Receipt(Base):
    __tablename__ = "receipts"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    payload: Mapped[str]
    # 配置删掉后仍保留请求与编号。原请求的重试不能把它重新建出来。
    agent_id: Mapped[int] = mapped_column(unique=True)

class Version(Base):
    __tablename__ = "cache_version"
    id: Mapped[int] = mapped_column(primary_key=True)
    value: Mapped[str] = mapped_column(String(32))
