"""휴대폰에서 열리지 않는 앱 주소 알리기.

서버에 모아 두고, 관리자가 GitHub 토큰을 넣었으면 OneLink의 GitHub에 글로 올린다. 토큰은 앱에 넣어 배포할 수 없다.
누구나 꺼내 쓸 수 있기 때문이다. 보내는 것은 앱 이름, 앱을 여는 주소의 앞부분, 휴대폰 종류, OneLink 버전뿐이다.
"""

import json
import logging
import re
import threading

import httpcore
from fastapi import APIRouter, BackgroundTasks, HTTPException
from sqlalchemy import func, select

from .. import config, i18n, schemas, vault
from ..auth import DB, AdminUser, CurrentUser, report_limit
from ..db import SessionLocal, utcnow
from ..models import AppReport
from ..settings import get_text, put

router = APIRouter()
log = logging.getLogger("onelink.reports")
API = "https://api.github.com/repos/zardkim/onelink/issues"
KEY = "github_token"
MOST = 200
_sending = threading.Lock()
last_error = ""


def public_part(address: str) -> str:
    """주소의 뒤에는 개인 정보가 있을 수 있어 앞부분만 남긴다."""
    store = re.match(r"itms-apps://apps\.apple\.com/[a-z]{2}/app/id\d{1,12}", address)
    return store[0] if store else f"{address.partition(':')[0].lower()[:100]}://"


def _plain(text: str) -> str:
    return re.sub(r"[`\s]+", " ", text).strip() or "-"


def _post(token: str, row: AppReport) -> str:
    body = {"title": f"[앱 연결 오류] {_plain(row.name)} ({row.address})",
            "body": f"휴대폰에서 앱이 열리지 않습니다. / This app address does not open.\n\n- 앱 / App: `{_plain(row.name)}`\n"
                    f"- 주소 / Address: `{row.address}`\n- 기기 / Device: `{_plain(row.device)}`\n- OneLink: {config.VERSION}\n"}
    response = httpcore.request("POST", API, content=json.dumps(body).encode(), extensions={"timeout": dict.fromkeys(("connect", "read", "write", "pool"), 15)}, headers={
        "Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "Content-Type": "application/json",
        "User-Agent": "OneLink", "X-GitHub-Api-Version": "2022-11-28"})
    if response.status == 201:
        url = str(json.loads(response.content).get("html_url", ""))
        return url if url.startswith("https://github.com/") else "https://github.com/zardkim/onelink/issues"
    raise ValueError("토큰이 맞지 않거나 기간이 지났습니다." if response.status == 401
                     else "이 토큰으로는 글을 올릴 수 없습니다. Issues 쓰기 권한이 있는지 확인해 주세요." if response.status in (403, 404)
                     else f"GitHub가 받지 않았습니다. ({response.status})")


def send_waiting() -> None:
    """아직 올리지 않은 것을 올린다. 같은 앱은 한 번만 올린다."""
    global last_error
    with _sending, SessionLocal() as db:
        token = vault.unseal(get_text(db, KEY))
        if not token:
            return
        for row in db.scalars(select(AppReport).where(AppReport.issue == "").order_by(AppReport.id)).all():
            try:
                row.issue = _post(token, row)
            except Exception as exc:
                last_error = str(exc) if isinstance(exc, ValueError) else "GitHub에 연결하지 못했습니다."
                log.warning("앱 연결 오류를 GitHub에 올리지 못함: %s", type(exc).__name__)
                return
            db.commit()
        last_error = ""


@router.post("/app-reports")
def report(body: schemas.AppReportIn, tasks: BackgroundTasks, user: CurrentUser, db: DB) -> dict[str, bool]:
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
    auto = bool(vault.unseal(get_text(db, KEY)))
    if auto:
        tasks.add_task(send_waiting)
    return {"auto": auto}


def _all(db) -> dict:
    return {"items": db.scalars(select(AppReport).order_by(AppReport.last_at.desc())).all(),
            "auto": bool(vault.unseal(get_text(db, KEY))), "error": i18n.t(last_error)}


@router.get("/admin/app-reports", response_model=schemas.AppReports)
def reports(_: AdminUser, db: DB):
    return _all(db)


@router.put("/admin/app-reports/token", response_model=schemas.AppReports)
def set_token(body: schemas.GithubToken, _: AdminUser, db: DB):
    """비우면 자동으로 올리지 않는다. 넣으면 기다리던 것부터 올려 본다."""
    global last_error
    put(db, KEY, vault.seal(body.token))
    db.commit()
    last_error = ""
    send_waiting()
    db.expire_all()
    return _all(db)


@router.delete("/admin/app-reports/{report_id}", response_model=schemas.AppReports)
def forget(report_id: int, _: AdminUser, db: DB):
    if row := db.get(AppReport, report_id):
        db.delete(row)
        db.commit()
    return _all(db)
