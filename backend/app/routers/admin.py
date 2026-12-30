import logging
import sqlite3
import tempfile
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from sqlalchemy import func, select

from .. import backups, config, favicons, i18n, schemas, starter, status, wallpaper
from ..auth import DB, AdminUser, end_sessions, hash_password
from ..models import Bookmark, User
from ..settings import DEFAULTS, get_bool, get_int, put, site_name
from .account import create_user

router = APIRouter(prefix="/admin")
log = logging.getLogger("onelink.admin")


def _get(db, user_id: int) -> User:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(404, "사용자를 찾을 수 없습니다.")
    return user


def _require_admin_left(db) -> None:
    db.flush()
    count = db.scalar(select(func.count()).where(User.role == "admin", User.is_active.is_(True)))
    if not count:
        db.rollback()
        raise HTTPException(409, "관리자가 한 명은 있어야 합니다.")


@router.get("/users", response_model=list[schemas.UserOut])
def users(_: AdminUser, db: DB):
    return db.scalars(select(User).order_by(User.id)).all()


@router.post("/users", status_code=201, response_model=schemas.UserOut)
def add_user(body: schemas.UserCreate, _: AdminUser, db: DB):
    user = create_user(db, body.username, body.password, body.role)
    starter.finish(db, user)
    return user


@router.patch("/users/{user_id}", response_model=schemas.UserOut)
def update_user(user_id: int, body: schemas.UserUpdate, _: AdminUser, db: DB):
    user = _get(db, user_id)
    if body.role is not None:
        user.role = body.role
    if body.is_active is not None:
        user.is_active = body.is_active
    if body.password is not None:
        user.password_hash = hash_password(body.password)
    _require_admin_left(db)
    if body.is_active is False or body.password is not None:
        end_sessions(db, user.id)
    db.commit()
    return user


@router.delete("/users/{user_id}", status_code=204)
def delete_user(user_id: int, _: AdminUser, db: DB):
    db.delete(_get(db, user_id))
    _require_admin_left(db)
    db.commit()
    wallpaper.clear(user_id)


PLAN = ("backup_every", "backup_day", "backup_minute")


@router.get("/settings", response_model=schemas.ServerSettings)
def settings(_: AdminUser, db: DB):
    return {**{key: get_int(db, key) for key in DEFAULTS}, "site_name": site_name(db)}


@router.put("/settings", response_model=schemas.ServerSettings)
def update_settings(body: schemas.ServerSettings, _: AdminUser, db: DB):
    changed = body.allow_lan != get_bool(db, "allow_lan")
    plan = [get_int(db, key) for key in PLAN]
    for key, value in body.model_dump(exclude_none=True).items():
        put(db, key, value)
    db.flush()
    if plan != [get_int(db, key) for key in PLAN]:
        backups.mark(db)
    if changed:
        status.forget_lan(db)
    db.commit()
    if changed and body.allow_lan:  # 그동안 접속할 수 없던 내부망 사이트의 아이콘을 다시 가져온다.
        for bookmark_id in db.scalars(select(Bookmark.id).where(Bookmark.favicon_id.is_(None))):
            favicons.enqueue(bookmark_id)
    return settings(_, db)


def _backups() -> dict:
    items = [{"name": p.name, "at": backups.taken_at(p), "kind": backups.kind_of(p), "size": p.stat().st_size}
             for p in reversed(backups.found())]
    return {"items": items, "error": i18n.t(backups.last_error), "next": backups.next_at(), "zone": backups.zone()}


def _backup(name: str) -> Path:
    try:
        return backups.get(name)
    except backups.BadBackup:
        raise HTTPException(404, "백업 파일이 없습니다.") from None


def _restore(source: Path) -> None:
    try:
        backups.restore_live(source)
    except backups.BadBackup as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        log.exception("되돌리기 실패")
        raise HTTPException(500, "되돌리지 못했습니다. 디스크 공간과 폴더 권한을 확인해 주세요.") from exc


@router.get("/backup", response_model=schemas.BackupStatus)
def backup_status(_: AdminUser):
    return _backups()


@router.post("/backup", response_model=schemas.BackupStatus)
def backup_now(_: AdminUser):
    try:
        backups.create("manual")
    except (OSError, sqlite3.Error, backups.BadBackup) as exc:
        raise HTTPException(500, "백업하지 못했습니다. 디스크 공간과 폴더 권한을 확인해 주세요.") from exc
    return _backups()


@router.get("/backup/{name}")
def download_backup(name: str, _: AdminUser):
    """비밀번호 해시와 암호화한 API 키가 들어 있다."""
    path = _backup(name)
    return FileResponse(path, media_type="application/octet-stream", filename=path.name)


@router.delete("/backup/{name}", response_model=schemas.BackupStatus)
def delete_backup(name: str, _: AdminUser):
    _backup(name).unlink(missing_ok=True)
    return _backups()


@router.post("/backup/{name}/restore", status_code=204)
def restore_backup(name: str, _: AdminUser):
    _restore(_backup(name))


@router.post("/restore", status_code=204)
async def restore_file(request: Request, _: AdminUser):
    """내려받아 둔 백업 파일로 되돌린다. 클 수 있어 메모리에 모으지 않고 받는다."""
    config.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=config.BACKUP_DIR, prefix=".upload-") as part:
        size = 0
        async for chunk in request.stream():
            size += len(chunk)
            if size > config.MAX_BACKUP:
                raise HTTPException(413, "백업 파일이 너무 큽니다.")
            await run_in_threadpool(part.write, chunk)
        part.flush()
        await run_in_threadpool(_restore, Path(part.name))
