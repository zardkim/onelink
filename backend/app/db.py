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

# 연결 수에 한도를 두지 않는다(max_overflow=-1). 요청 하나는 여러 번에 나누어 스레드를 빌리므로, 한도가 있으면
# 스레드를 모두 차지한 요청들은 연결을, 연결을 쥔 요청들은 스레드를 기다리며 서버가 멈춘다. SQLite의 연결은 파일을 여는 정도로 가볍다.
engine = create_engine(
    f"sqlite:///{config.DB_PATH}", connect_args={"check_same_thread": False, "timeout": 10},
    pool_size=10, max_overflow=-1,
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


def _alembic() -> Config:
    cfg = Config()
    cfg.set_main_option("script_location", str(Path(__file__).parent.parent / "migrations"))
    return cfg


def knows(version: str) -> bool:
    """이 프로그램이 다룰 수 있는 데이터 구조인지."""
    return version in {r.revision for r in ScriptDirectory.from_config(_alembic()).walk_revisions()}


def migrate(save: bool = True) -> None:
    """데이터 구조를 지금 버전에 맞춘다. save면 바꾸기 전에 백업한다."""
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    cfg = _alembic()
    head = ScriptDirectory.from_config(cfg).get_current_head()
    with engine.connect() as conn:
        current = MigrationContext.configure(conn).get_current_revision()
    if current == head:
        return
    if current is not None and save:
        from .backups import before_update  # backups가 이 모듈을 쓴다

        before_update(current)
    with engine.connect() as conn:
        # 테이블을 새로 만들어 바꾸는 변경에서 연결된 데이터가 함께 지워지지 않게 한다.
        conn.exec_driver_sql("PRAGMA foreign_keys=OFF")
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")
        conn.commit()
        conn.invalidate()  # 이 설정이 남은 연결을 다시 쓰지 않는다
