import json

from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, func, select

from .. import favicons, schemas, status, trash
from ..auth import DB, AdminUser
from ..models import Trash, User

router = APIRouter(prefix="/admin/trash")
SHOWN = 500


def _get(db, item_id: int) -> Trash:
    row = db.get(Trash, item_id)
    if not row:
        raise HTTPException(404, "휴지통에 없는 항목입니다. 목록을 새로 고쳐 주세요.")
    return row


def _out(item: Trash, username: str) -> dict:
    """히든 카테고리에서 지운 것은 관리자에게도 이름과 주소를 보여 주지 않는다."""
    data, clear = json.loads(item.data), not item.hidden
    return {"id": item.id, "kind": item.kind, "username": username, "hidden": item.hidden, "deleted_at": item.deleted_at,
            "name": item.name if clear else "", "count": len(data["bookmarks"]),
            "category": data["category"]["name"] if clear else "",
            "url": data["bookmarks"][0]["url"] if clear and item.kind == "bookmark" else ""}


@router.get("", response_model=schemas.TrashList)
def items(_: AdminUser, db: DB):
    rows = db.execute(select(Trash, User.username).join(User, User.id == Trash.user_id)
                      .order_by(Trash.deleted_at.desc(), Trash.id.desc()).limit(SHOWN))
    return {"days": trash.KEEP.days, "total": db.scalar(select(func.count()).select_from(Trash)),
            "items": [_out(*row) for row in rows]}


@router.post("/{item_id}/restore", status_code=204)
def restore(item_id: int, _: AdminUser, db: DB):
    again = trash.restore(db, _get(db, item_id))
    db.commit()
    for bookmark_id in again:
        favicons.enqueue(bookmark_id)
    status.wake()


@router.delete("/{item_id}", status_code=204)
def remove(item_id: int, _: AdminUser, db: DB):
    db.delete(_get(db, item_id))
    db.commit()


@router.delete("", status_code=204)
def empty(_: AdminUser, db: DB):
    db.execute(delete(Trash))
    db.commit()
