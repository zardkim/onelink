"""DB 사본 만들기와 되돌리기.

되돌리기: python -m app.backups            사본 목록
          python -m app.backups 파일이름   그 사본으로 되돌림 (latest는 가장 최근 것)
"""

import logging
import re
import sqlite3
import sys
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path

from . import config, i18n
from .db import knows, utcnow

log = logging.getLogger("onelink.backups")
NAME = re.compile(r"onelink-(\d{8}-\d{6})-([a-z-]+)\.db")
KEEP = 7
last_error = ""


class BadBackup(Exception):
    pass


def taken_at(path: Path) -> datetime:
    return datetime.strptime(NAME.fullmatch(path.name)[1], "%Y%m%d-%H%M%S")


def found(label: str | None = None) -> list[Path]:
    """오래된 것부터."""
    files = [(p, m) for p in config.BACKUP_DIR.glob("onelink-*.db") if (m := NAME.fullmatch(p.name))]
    return sorted(p for p, m in files if label in (None, m[2]))


def create(label: str) -> Path:
    """실행 중에도 안전한 SQLite 백업 기능으로 사본을 만든다. 다 만든 뒤에만 제 이름을 붙인다."""
    config.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    target = config.BACKUP_DIR / f"onelink-{utcnow():%Y%m%d-%H%M%S}-{label}.db"
    part = target.with_suffix(".part")
    part.unlink(missing_ok=True)
    try:
        # 비밀번호 해시와 API 키가 들어 있으므로 소유자만 읽게 한다.
        part.touch(mode=0o600)
        with closing(sqlite3.connect(config.DB_PATH)) as source, closing(sqlite3.connect(part)) as copy:
            source.backup(copy)
            copy.execute("PRAGMA journal_mode=DELETE")  # 파일 하나만 옮겨도 되게 한다
            if copy.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise BadBackup("DB가 손상되어 백업하지 못했습니다.")
        part.rename(target)
    finally:
        part.unlink(missing_ok=True)
    for old in found(label)[:-KEEP]:
        old.unlink()
    return target


def daily() -> None:
    """마지막 매일 백업에서 하루가 지났으면 새로 만든다."""
    global last_error
    recent = found("daily")
    if recent and utcnow() - timedelta(days=1) < taken_at(recent[-1]) <= utcnow():
        return
    try:
        create("daily")
        last_error = ""
    except Exception as exc:
        last_error = str(exc) if isinstance(exc, BadBackup) else "디스크 공간과 폴더 권한을 확인해 주세요."
        log.exception("매일 백업 실패")


def restore(name: str) -> Path:
    """사본의 내용으로 DB를 바꾼다. 지금 DB는 before-restore 사본으로 남긴다."""
    files = {p.name: p for p in found()}
    source = found()[-1] if name == "latest" and files else files.get(name)
    if not source:
        raise BadBackup(f"{config.BACKUP_DIR}에 {name} 파일이 없습니다.")
    with closing(sqlite3.connect(f"{source.as_uri()}?mode=ro", uri=True)) as copy:
        try:
            healthy = copy.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            version = copy.execute("select version_num from alembic_version").fetchone()[0]
            copy.execute("select 1 from users limit 1")
        except (sqlite3.DatabaseError, TypeError) as exc:
            raise BadBackup("OneLink 백업 파일이 아니거나 손상되었습니다.") from exc
        if not healthy:
            raise BadBackup("백업 파일이 손상되었습니다.")
        if not knows(version):
            raise BadBackup("더 새 버전의 OneLink에서 만든 백업입니다. OneLink를 먼저 업데이트해 주세요.")
        if config.DB_PATH.exists():
            try:
                create("before-restore")
            except (BadBackup, sqlite3.DatabaseError):
                # 지금 DB가 깨져서 되돌리는 경우다. 파일째 옮겨 두고 새로 쓴다.
                for suffix in ("", "-wal", "-shm"):
                    old = Path(f"{config.DB_PATH}{suffix}")
                    if old.exists():
                        old.rename(config.BACKUP_DIR / f"damaged-{utcnow():%Y%m%d-%H%M%S}.db{suffix}")
        with closing(sqlite3.connect(config.DB_PATH, timeout=10)) as live:
            copy.backup(live)
            # 그 뒤에 로그아웃한 기기가 다시 살아나지 않게 한다.
            live.execute("delete from sessions")
            live.commit()
    return source


def both(text: str) -> str:
    """명령줄에서는 사용자의 언어를 알 수 없어 둘 다 보여 준다."""
    return f"{text}\n{i18n.t(text, 'en')}"


def main(args: list[str]) -> int:
    if not args:
        names = [p.name for p in found()]
        print("\n".join(names) if names else both("백업 파일이 없습니다."))
        return 0
    try:
        source = restore(args[0])
    except BadBackup as exc:
        print(both(str(exc)), file=sys.stderr)
        return 1
    print(both(f"{source.name}(으)로 되돌렸습니다. 서버를 다시 시작하고 로그인해 주세요."))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
