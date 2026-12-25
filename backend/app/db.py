import sqlite3
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from . import config

engine = create_engine(
    f"sqlite:///{config.DB_PATH}", connect_args={"check_same_thread": False, "timeout": 10}
)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


@event.listens_for(engine, "connect")
def _pragmas(conn, _record):
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA foreign_keys=ON")


def get_db() -> Iterator[Session]:
    with SessionLocal() as db:
        yield db


def utcnow() -> datetime:
    """SQLite는 시간대를 저장하지 않으므로 항상 UTC를 시간대 없이 다룬다."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def backup(label: str, keep: int = 7) -> Path:
    """실행 중에도 안전한 SQLite 백업 기능으로 사본을 만든다."""
    config.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    target = config.BACKUP_DIR / f"onelink-{utcnow():%Y%m%d-%H%M%S}-{label}.db"
    source, copy = sqlite3.connect(config.DB_PATH), sqlite3.connect(target)
    try:
        source.backup(copy)
    finally:
        copy.close()
        source.close()
    for old in sorted(config.BACKUP_DIR.glob(f"onelink-*-{label}.db"))[:-keep]:
        old.unlink()
    return target


def migrate() -> None:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    cfg = Config()
    cfg.set_main_option("script_location", str(Path(__file__).parent.parent / "migrations"))
    head = ScriptDirectory.from_config(cfg).get_current_head()
    with engine.connect() as conn:
        current = MigrationContext.configure(conn).get_current_revision()
    if current == head:
        return
    if current is not None:
        backup("before-update")
    with engine.connect() as conn:
        # 테이블을 새로 만들어 바꾸는 변경에서 연결된 데이터가 함께 지워지지 않게 한다.
        conn.exec_driver_sql("PRAGMA foreign_keys=OFF")
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")
        conn.commit()
        conn.invalidate()  # 이 설정이 남은 연결을 다시 쓰지 않는다
