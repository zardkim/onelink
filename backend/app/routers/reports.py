"""휴대폰에서 열리지 않는 앱 주소 알리기.

알리는 사람이 내용이 채워진 GitHub 글쓰기 화면에서 직접 올린다(frontend/src/project.ts). 여기에는 관리자가 볼 기록만 남긴다.
남기는 것은 앱 이름, 앱을 여는 주소의 앞부분, 휴대폰 종류뿐이다.
"""

import re

from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from .. import schemas
from ..auth import DB, AdminUser, CurrentUser, report_limit
from ..db import utcnow
from ..models import AppReport

router = APIRouter()
MOST = 200


def public_part(address: str) -> str:
    """주소의 뒤에는 개인 정보가 있을 수 있어 앞부분만 남긴다."""
    store = re.match(r"itms-apps://apps\.apple\.com/[a-z]{2}/app/id\d{1,12}", address)
    return store[0] if store else f"{address.partition(':')[0].lower()[:100]}://"


@router.post("/app-reports", status_code=204)
def report(body: schemas.AppReportIn, user: CurrentUser, db: DB):
    if not body.address:
        raise HTTPException(422, "앱 주소는 youtube:// 같은 형식으로 적어 주세요.")
    report_limit.hit(str(user.id))
    address = public_part(body.address)
    row = db.scalar(select(AppReport).where(AppReport.address == address))
    if row:
        row.count, row.last_at, row.device, row.name = row.count + 1, utcnow(), body.device, body.name or row.name
    elif db.scalar(select(func.count()).select_from(AppReport)) < MOST:
        db.add(AppReport(address=address, name=body.name, device=body.device))
    db.commit()


@router.get("/admin/app-reports", response_model=list[schemas.AppReportOut])
def reports(_: AdminUser, db: DB):
    return db.scalars(select(AppReport).order_by(AppReport.last_at.desc())).all()


@router.delete("/admin/app-reports/{report_id}", response_model=list[schemas.AppReportOut])
def forget(report_id: int, admin: AdminUser, db: DB):
    if row := db.get(AppReport, report_id):
        db.delete(row)
        db.commit()
    return reports(admin, db)
