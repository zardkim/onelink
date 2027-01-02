from fastapi import APIRouter, HTTPException

from .. import changes, i18n, schemas, urls, web_search
from ..auth import DB, AdminUser, CurrentUser, web_limit
from ..settings import put

router = APIRouter()


@router.post("/web-search", response_model=list[schemas.WebResult])
def find(body: schemas.WebSearch, user: CurrentUser, db: DB):
    """찾는 말이 접속 기록에 남지 않도록 본문으로 받는다."""
    base = web_search.address(db)
    if not base:
        raise HTTPException(404, "SearXNG가 연결되어 있지 않습니다.")
    web_limit.hit(str(user.id))
    db.commit()
    try:
        return web_search.search(base, body.engine, body.q)
    except web_search.WebSearchError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.get("/admin/web-search", response_model=schemas.WebSearchSettings)
def settings(_: AdminUser, db: DB):
    return {"url": web_search.address(db)}


@router.put("/admin/web-search", response_model=schemas.WebSearchSettings)
def update(body: schemas.WebSearchAddress, _: AdminUser, db: DB):
    """실제로 찾아 본 뒤에 저장한다. 비우면 연결을 끊는다."""
    db.commit()
    base, engines = "", []
    if body.url:
        try:
            base = web_search.clean_url(body.url)
            engines = web_search.check(base)
        except (urls.InvalidUrl, web_search.WebSearchError) as exc:
            raise HTTPException(400, str(exc)) from exc
    put(db, web_search.SETTING, base)
    db.commit()
    changes.bump(changes.EVERYONE)  # 열려 있는 화면의 검색창도 곧 바뀐다
    return {"url": base, "engines": [e | {"error": i18n.t(e["error"])} for e in engines]}
