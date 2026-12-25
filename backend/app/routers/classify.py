from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from .. import ai, classify, favicons, i18n, schemas, vault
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

    target, allow_lan = ai.target(db), get_bool(db, "allow_lan")
    db.commit()  # 답을 기다리는 동안 DB 연결을 붙잡지 않는다
    try:
        ai_limit.hit(str(user.id))
        title, description = body.title, ""
        if not title:
            title, description = favicons.describe(body.url, allow_lan)
        site = {"address": classify.public_part(body.url), "title": title[:200], "description": description[:300]}
        chosen, name = ai.choose(target, site, categories)
    except (ai.AiError, HTTPException):
        return choice._asdict()
    if name:  # 이미 있는 이름을 새로 만들자고 하면 있는 것을 쓴다
        chosen = next((i for i, n in categories.items() if n.casefold() == name.casefold()), None)
    return {"category_id": chosen, "new_name": None if chosen else name, "source": "ai"}


def _settings(db) -> dict:
    providers = []
    for name, provider in ai.PROVIDERS.items():
        to = ai.target(db, name)
        providers.append({
            "id": name, "name": i18n.t(provider.name), "model": to.model, "url": to.url, "has_key": bool(to.key),
            "key_lost": bool(get_text(db, ai.setting_name("key", name))) and not to.key, "models": [{"id": k, "name": v} for k, v in provider.models.items()],
        })
    return {"enabled": ai.enabled(db), "provider": ai.current(db), "providers": providers, "last_error": i18n.t(ai.last_error)}


def _target(db, body: schemas.AiTarget) -> ai.Target:
    """저장된 값에 이번에 입력한 값을 덮어쓴다."""
    if body.provider not in ai.PROVIDERS:
        raise HTTPException(422, "고를 수 없는 AI입니다.")
    saved = ai.target(db, body.provider)
    key, url = saved.key, ""
    if body.provider == "local":
        try:
            url = ai.clean_url(body.url or saved.url)
        except ai.AiError as exc:
            raise HTTPException(422, str(exc)) from exc
        if url != saved.url:
            key = ""  # 저장된 키를 다른 서버로 보내지 않는다
    if body.api_key:
        key = body.api_key
    return ai.Target(body.provider, (body.model or saved.model).removeprefix("models/"), key, url)


@router.get("/admin/ai", response_model=schemas.AiSettings)
def ai_settings(_: AdminUser, db: DB):
    return _settings(db)


@router.post("/admin/ai/models", response_model=list[str])
def ai_models(body: schemas.AiTarget, _: AdminUser, db: DB):
    """로컬 LLM에 설치된 모델"""
    if body.provider != "local":
        raise HTTPException(422, "고를 수 없는 AI입니다.")
    target = _target(db, body)
    db.commit()
    try:
        return ai.local_models(target)
    except ai.AiError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.put("/admin/ai", response_model=schemas.AiSettings)
def update_ai(body: schemas.AiTarget, _: AdminUser, db: DB):
    """접속을 확인한 뒤 저장하고 켠다. 키는 암호화해 저장하고 다시 보여 주지 않는다."""
    target = _target(db, body)
    if target.provider != "local" and not target.key:
        raise HTTPException(422, "API 키를 입력해 주세요.")
    if not target.model:
        raise HTTPException(422, "모델을 골라 주세요.")
    db.commit()
    try:
        ai.verify(target)
    except ai.AiError as exc:
        raise HTTPException(400, str(exc)) from exc
    ai.last_error = ""
    put(db, "ai_enabled", True)
    put(db, "ai_provider", target.provider)
    put(db, ai.setting_name("model", target.provider), target.model)
    if target.provider == "local":
        put(db, "ai_url_local", target.url)
    if body.api_key or target.provider == "local":
        put(db, ai.setting_name("key", target.provider), vault.seal(target.key))
    db.commit()
    return _settings(db)


@router.delete("/admin/ai", response_model=schemas.AiSettings)
def turn_off_ai(_: AdminUser, db: DB):
    ai.last_error = ""
    put(db, "ai_enabled", False)
    db.commit()
    return _settings(db)


@router.delete("/admin/ai/{provider}/key", response_model=schemas.AiSettings)
def forget_ai_key(provider: str, _: AdminUser, db: DB):
    """저장된 키를 지운다. 쓰고 있던 AI라면 함께 꺼진다."""
    if provider not in ai.PROVIDERS:
        raise HTTPException(422, "고를 수 없는 AI입니다.")
    put(db, ai.setting_name("key", provider), "")
    if provider == ai.current(db):
        put(db, "ai_enabled", False)
    db.commit()
    return _settings(db)
