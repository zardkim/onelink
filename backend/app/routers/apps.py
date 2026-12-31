"""휴대폰 앱 목록 내주기와 새 목록 확인."""

from fastapi import APIRouter, HTTPException

from .. import i18n, phone_apps, schemas
from ..auth import AdminUser, CurrentUser

router = APIRouter()


def _status() -> dict:
    now = phone_apps.current()
    return {"count": sum(len(g["apps"]) for g in now["groups"]), "revision": now["revision"], "updated": now["updated"],
            "checked_at": phone_apps.checked_at, "error": i18n.t(phone_apps.last_error)}


@router.get("/apps", response_model=schemas.AppList)
def apps(_: CurrentUser):
    return phone_apps.current()


@router.get("/admin/apps", response_model=schemas.AppListStatus)
def status(_: AdminUser):
    return _status()


@router.post("/admin/apps", response_model=schemas.AppListStatus)
def check_now(_: AdminUser):
    phone_apps.refresh()
    if phone_apps.last_error:
        raise HTTPException(502, phone_apps.last_error)
    return _status()
