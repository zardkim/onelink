"""백업 만들기와 되돌리기.

백업은 zip 파일 하나다. 안에 DB, 배경 사진, 사이트 아이콘이 들어 있다. 0.38.0까지 만든 .db 파일로도 되돌릴 수 있다.

되돌리기: python -m app.backups            백업 목록
          python -m app.backups 파일이름   그 백업으로 되돌림 (latest는 가장 최근 것)
"""

import calendar
import logging
import re
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
import zipfile
from collections.abc import Iterator
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import config, i18n
from .db import SessionLocal, engine, knows, migrate, utcnow
from .settings import get_int, get_text, put

log = logging.getLogger("onelink.backups")
NAME = re.compile(r"onelink-(\d{8}-\d{6})-([a-z-]+)\.(?:zip|db)")
# 백업에 함께 넣는 폴더와 그 안의 파일 이름
FOLDERS = {"favicons": (config.FAVICON_DIR, re.compile(r"[0-9a-f]{64}\.png")),
           "wallpapers": (config.WALLPAPER_DIR, re.compile(r"\d+-[0-9a-f]{64}\.jpg"))}
KEEP = 3
# 압축을 풀었을 때의 크기 한도
MAX_DB = 4 * 1024**3
MAX_IMAGE = 20 * 1024**2
AUTO = ("auto", "daily")  # daily는 0.38.0까지 쓰던 이름
last_error = ""
_retry = 0.0
_busy = threading.RLock()
restoring = False


class BadBackup(Exception):
    pass


def taken_at(path: Path) -> datetime:
    return datetime.strptime(NAME.fullmatch(path.name)[1], "%Y%m%d-%H%M%S")


def kind_of(path: Path) -> str:
    kind = NAME.fullmatch(path.name)[2]
    return "auto" if kind in AUTO else kind


def found(kind: str | None = None) -> list[Path]:
    """오래된 것부터."""
    files = [p for p in config.BACKUP_DIR.glob("onelink-*") if NAME.fullmatch(p.name)]
    return sorted((p for p in files if kind in (None, kind_of(p))), key=lambda p: (taken_at(p), p.stat().st_mtime_ns))


def get(name: str) -> Path:
    path = next((p for p in found() if p.name == name), None)
    if not path:
        raise BadBackup(f"{config.BACKUP_DIR}에 {name} 파일이 없습니다.")
    return path


def _revision(db: sqlite3.Connection) -> str:
    return db.execute("select version_num from alembic_version").fetchone()[0]


def before_update(revision: str) -> None:
    """업데이트가 실패해 서버가 되풀이해 다시 시작할 때, 같은 백업을 또 만들어 멀쩡한 백업을 밀어내지 않는다."""
    last = found()[-1:]
    if last and kind_of(last[0]) == "before-update" and zipfile.is_zipfile(last[0]):
        with zipfile.ZipFile(last[0]) as pack:
            if pack.comment.decode() == revision:
                return
    create("before-update")


def _copy_db(target: Path) -> None:
    """실행 중에도 안전한 SQLite 백업 기능으로 사본을 만든다."""
    with closing(sqlite3.connect(config.DB_PATH)) as source, closing(sqlite3.connect(target)) as copy:
        source.backup(copy)
        copy.execute("PRAGMA journal_mode=DELETE")  # 파일 하나만 옮겨도 되게 한다
        if copy.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise BadBackup("DB가 손상되어 백업하지 못했습니다.")


def create(kind: str, spare: Path | None = None) -> Path:
    """백업을 만들고 최근 것부터 KEEP개만 남긴다. spare는 지우지 않는다. 다 만든 뒤에만 제 이름을 붙인다."""
    with _busy:
        config.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=config.BACKUP_DIR, prefix=".making-") as work:
            db, part = Path(work, "onelink.db"), Path(work, "part.zip")
            _copy_db(db)
            # 비밀번호 해시와 암호화한 API 키가 들어 있으므로 소유자만 읽게 한다.
            part.touch(mode=0o600)
            with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as pack:
                pack.write(db, "onelink.db")
                with closing(sqlite3.connect(db)) as copy:
                    pack.comment = _revision(copy).encode()
                for folder, (where, name) in FOLDERS.items():
                    for path in sorted(where.glob("*")):
                        if name.fullmatch(path.name):
                            try:
                                pack.write(path, f"{folder}/{path.name}", zipfile.ZIP_STORED)
                            except FileNotFoundError:
                                pass  # 그 사이 지워진 사진
            target = config.BACKUP_DIR / f"onelink-{utcnow():%Y%m%d-%H%M%S}-{kind}.zip"
            part.rename(target)
        extra = len(found()) - KEEP
        for old in found():
            if extra > 0 and old not in (target, spare):
                old.unlink()
                extra -= 1
        return target


# ── 예약 ──────────────────────────────────────────────

def _slots(now: datetime, every: int, day: int, minute: int) -> Iterator[datetime]:
    """서버 시간으로 정한 백업 시각을 now의 앞뒤로 차례대로."""
    for offset in range(-62, 63):
        at = (now + timedelta(days=offset)).replace(hour=minute // 60, minute=minute % 60, second=0, microsecond=0)
        if every == 7 and at.weekday() != day % 7:
            continue
        # 31일처럼 그 달에 없는 날이면 마지막 날에 한다.
        if every == 30 and at.day != min(max(day, 1), calendar.monthrange(at.year, at.month)[1]):
            continue
        yield at


def _plan(db) -> tuple[int, int, int]:
    return get_int(db, "backup_every"), get_int(db, "backup_day"), get_int(db, "backup_minute")


def _utc(local: datetime) -> datetime:
    return local.astimezone(timezone.utc).replace(tzinfo=None)


def next_at() -> datetime | None:
    with SessionLocal() as db:
        every, day, minute = _plan(db)
    now = datetime.now()
    return _utc(next(at for at in _slots(now, every, day, minute) if at > now)) if every else None


def mark(db) -> None:
    """지금까지의 예약은 지난 것으로 본다. 예약을 바꾸거나 되돌린 직후에 바로 백업하지 않게 한다."""
    put(db, "backup_last", utcnow().isoformat())


def scheduled() -> None:
    """정한 시각이 지났고 그 뒤로 자동 백업을 하지 않았으면 만든다. 서버가 꺼져 있었다면 켜진 뒤에 한다."""
    global last_error, _retry
    if time.monotonic() < _retry:  # 실패한 뒤에는 한 시간 쉬었다 다시 한다
        return
    with SessionLocal() as db:
        every, day, minute = _plan(db)
        saved = get_text(db, "backup_last")
    if not every:
        last_error = ""
        return
    recent = found("auto")
    last = datetime.fromisoformat(saved) if saved else taken_at(recent[-1]) if recent else None
    now = datetime.now()
    due = _utc([at for at in _slots(now, every, day, minute) if at <= now][-1])
    if last and due <= last <= utcnow():
        return
    try:
        create("auto")
        with SessionLocal() as db:
            mark(db)
            db.commit()
        last_error = ""
    except Exception as exc:
        _retry = time.monotonic() + 3600
        last_error = str(exc) if isinstance(exc, BadBackup) else "디스크 공간과 폴더 권한을 확인해 주세요."
        log.exception("자동 백업 실패")


# ── 되돌리기 ──────────────────────────────────────────

def _unpack(source: Path, work: Path) -> Path:
    """백업의 내용을 work에 풀고 DB의 경로를 돌려준다. 이름이 맞는 파일만 꺼낸다."""
    db = work / "onelink.db"
    with open(source, "rb") as file:
        if file.read(16) == b"SQLite format 3\0":
            shutil.copyfile(source, db)
            return db
    try:
        with zipfile.ZipFile(source) as pack:
            for item in pack.infolist():
                folder, _, name = item.filename.rpartition("/")
                if item.filename == "onelink.db":
                    limit, target = MAX_DB, db
                elif folder in FOLDERS and FOLDERS[folder][1].fullmatch(name):
                    limit, target = MAX_IMAGE, work / folder / name
                else:
                    continue
                if item.file_size > limit:
                    raise BadBackup("백업 파일이 너무 큽니다.")
                target.parent.mkdir(exist_ok=True)
                with pack.open(item) as packed, open(target, "wb") as out:
                    shutil.copyfileobj(packed, out)
    except (zipfile.BadZipFile, EOFError, NotImplementedError, RuntimeError, ValueError) as exc:
        raise BadBackup("OneLink 백업 파일이 아니거나 손상되었습니다.") from exc
    if not db.is_file():
        raise BadBackup("OneLink 백업 파일이 아니거나 손상되었습니다.")
    return db


def _check(path: Path) -> None:
    try:
        with closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)) as copy:
            healthy = copy.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
            version = _revision(copy)
            admins = copy.execute("select count(*) from users where role = 'admin' and is_active").fetchone()[0]
    except (sqlite3.DatabaseError, TypeError) as exc:
        raise BadBackup("OneLink 백업 파일이 아니거나 손상되었습니다.") from exc
    if not healthy:
        raise BadBackup("백업 파일이 손상되었습니다.")
    if not knows(version):
        raise BadBackup("더 새 버전의 OneLink에서 만든 백업입니다. OneLink를 먼저 업데이트해 주세요.")
    if not admins:
        raise BadBackup("백업에 로그인할 수 있는 관리자 계정이 없어 되돌리지 않았습니다.")


def _put(db: Path, work: Path) -> None:
    """푼 내용을 제자리에 넣는다."""
    with closing(sqlite3.connect(db)) as copy, closing(sqlite3.connect(config.DB_PATH, timeout=10)) as live:
        copy.backup(live)
        # 그 뒤에 로그아웃한 기기가 다시 살아나지 않게 한다.
        live.execute("delete from sessions")
        live.commit()
        columns = {row[1] for row in live.execute("pragma table_info(users)")}
        photos = {f"{i}-{digest}.jpg" for i, digest in live.execute("select id, photo from users where photo is not null")} if "photo" in columns else set()
    for folder, (where, _) in FOLDERS.items():
        where.mkdir(parents=True, exist_ok=True)
        for path in (work / folder).glob("*"):
            part = where / f"{path.name}.part"
            shutil.copyfile(path, part)
            part.replace(where / path.name)
    # 되돌린 DB에 없는 사진은 볼 수 없다. 되돌리기 전에 만든 백업에 들어 있다.
    for path in config.WALLPAPER_DIR.glob("*.jpg"):
        if path.name not in photos:
            path.unlink(missing_ok=True)


def _save_current(source: Path) -> Path | None:
    if not config.DB_PATH.exists():
        return None
    try:
        return create("before-restore", spare=source)
    except (BadBackup, sqlite3.DatabaseError):
        # 지금 DB가 깨져서 되돌리는 경우다. 파일째 옮겨 두고 새로 쓴다.
        for suffix in ("", "-wal", "-shm"):
            old = Path(f"{config.DB_PATH}{suffix}")
            if old.exists():
                old.rename(config.BACKUP_DIR / f"damaged-{utcnow():%Y%m%d-%H%M%S}.db{suffix}")
        return None


@contextmanager
def _opened(source: Path) -> Iterator[tuple[Path, Path]]:
    config.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=config.BACKUP_DIR, prefix=".restoring-") as folder:
        work = Path(folder)
        db = _unpack(source, work)
        _check(db)
        yield db, work


def restore(name: str) -> Path:
    """서버가 멈춰 있을 때 되돌린다. 지금 내용은 before-restore 백업으로 남긴다."""
    source = found()[-1] if name == "latest" and found() else get(name)
    with _busy, _opened(source) as (db, work):
        _save_current(source)
        _put(db, work)
    return source


def restore_live(source: Path) -> None:
    """실행 중인 서버에서 되돌리고, 옛 버전의 백업이면 지금 버전에 맞게 바꾼다. 실패하면 원래대로 둔다."""
    global restoring
    with _busy, _opened(source) as (db, work):
        restoring = True  # 이 동안 다른 요청은 main.py가 받지 않는다
        try:
            before = _save_current(source)
            try:
                _finish(db, work)
            except Exception:
                log.exception("되돌리지 못해 이전 내용으로 돌아갑니다.")
                if before:
                    with _opened(before) as (old, files):
                        _finish(old, files)
                raise
        finally:
            restoring = False


def _finish(db: Path, work: Path) -> None:
    from . import favicons, vault
    engine.dispose()
    _put(db, work)
    engine.dispose()
    migrate(save=False)
    with SessionLocal() as session:
        vault.prepare(session)
        mark(session)
        session.commit()
    favicons.resume()


def sweep_leftovers() -> None:
    """만들거나 되돌리다 서버가 꺼져 남은 임시 폴더를 지운다. 비밀번호 해시가 들어 있다."""
    for prefix in (".making-", ".restoring-", ".upload-"):
        for path in config.BACKUP_DIR.glob(f"{prefix}*"):
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)


def zone() -> str:
    """서버의 시간대. 예약 시각의 기준이다."""
    offset = time.strftime("%z")
    return f"UTC{offset[:3]}:{offset[3:]}"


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
