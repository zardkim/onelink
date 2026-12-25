from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from .. import ai, classify, favicons, i18n, schemas
from ..auth import DB, AdminUser, WebOrExtensionUser, ai_limit
from ..models import Bookmark, Category
from ..settings import get_bool, get_text, put
from .board import _categories, _check_space

router = APIRouter()


@router.post("/bookmarks/suggest", response_model=schemas.Suggestion)
def suggest(body: schemas.SuggestRequest, user: WebOrExtensionUser, db: DB):
    """규칙으로 바로 답한다. can_ask가 참이면 화면이 ask를 켜고 한 번 더 불러 AI의 답을 받는다."""
    _check_space(user, body.space)
    if not user.auto_category:
        return classify.Choice()._asdict()
    categories = {c.id: c.name for c in _categories(db, user) if c.space == body.space}
    host = classify.host_of(body.url)
    rows = db.execute(
        select(Bookmark.url, Bookmark.category_id).join(Category, Category.id == Bookmark.category_id)
        .where(Bookmark.user_id == user.id, Category.space == body.space,
               Bookmark.url.contains(host, autoescape=True))
    )
    choice = classify.by_rules(body.url, categories, [c for url, c in rows if classify.host_of(url) == host])
    choice = choice._replace(new_name=choice.new_name and i18n.t(choice.new_name))
    unsure = choice.category_id is None and not classify.is_private(host) and ai.enabled(db)
    if not (unsure and body.ask):
        return {**choice._asdict(), "can_ask": unsure}

    key, model, allow_lan = ai.api_key(db), ai.model(db), get_bool(db, "allow_lan")
    db.commit()  # 답을 기다리는 동안 DB 연결을 붙잡지 않는다
    try:
        ai_limit.hit(str(user.id))
        title, description = body.title, ""
        if not title:
            title, description = favicons.describe(body.url, allow_lan)
        site = {"address": classify.public_part(body.url), "title": title[:200], "description": description[:300]}
        chosen, name = ai.choose(key, model, site, categories)
    except (ai.AiError, HTTPException):
        return choice._asdict()
    if name:  # 이미 있는 이름을 새로 만들자고 하면 있는 것을 쓴다
        chosen = next((i for i, n in categories.items() if n.casefold() == name.casefold()), None)
    return {"category_id": chosen, "new_name": None if chosen else name, "source": "ai"}


def _settings(db) -> dict:
    return {"enabled": get_text(db, "ai_enabled") == "1", "model": ai.model(db), "has_key": bool(ai.api_key(db)),
            "models": [{"id": k, "name": v} for k, v in ai.MODELS.items()], "last_error": i18n.t(ai.last_error)}


@router.get("/admin/ai", response_model=schemas.AiSettings)
def ai_settings(_: AdminUser, db: DB):
    return _settings(db)


@router.put("/admin/ai", response_model=schemas.AiSettings)
def update_ai(body: schemas.AiUpdate, _: AdminUser, db: DB):
    """키는 저장만 하고 다시 보여 주지 않는다. 빈 문자열을 보내면 지운다."""
    if body.model not in ai.MODELS:
        raise HTTPException(422, "고를 수 없는 모델입니다.")
    key = ai.api_key(db) if body.api_key is None else body.api_key
    if body.enabled:
        if not key:
            raise HTTPException(422, "API 키를 입력해 주세요.")
        db.commit()
        try:
            ai.verify(key, body.model)
        except ai.AiError as exc:
            raise HTTPException(400, str(exc)) from exc
        ai.last_error = ""
    put(db, "ai_enabled", body.enabled)
    put(db, "ai_model", body.model)
    if body.api_key is not None:
        put(db, "ai_key", body.api_key)
    db.commit()
    return _settings(db)
