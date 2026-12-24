"""演示进程内 SQLite 与独立会话，不依赖持久化服务。"""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column


class Base(DeclarativeBase):
    pass


class Draft(Base):
    __tablename__ = "draft"
    id: Mapped[int] = mapped_column(primary_key=True)
    body: Mapped[str]


engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
with Session(engine) as db, db.begin():
    db.add(Draft(id=7, body="周五发版"))

with Session(engine) as db:
    assert db.get(Draft, 7).body == "周五发版"
    assert db.get(Draft, 8) is None
