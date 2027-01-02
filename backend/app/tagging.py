"""북마크에 태그를 지어 붙인다. AI가 켜져 있으면 물어보고, 아니면 사이트 종류와 사이트가 스스로 적어 둔 낱말에서 고른다."""

import logging
import re
from collections import Counter
from concurrent.futures import Future, ThreadPoolExecutor
from contextvars import copy_context
from typing import NamedTuple

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from . import ai, changes, classify, favicons, i18n
from .auth import ai_limit
from .db import SessionLocal
from .models import Bookmark, Category
from .schemas import tidy_tags
from .settings import get_bool

log = logging.getLogger("onelink.tagging")
MOST = 5  # 한 번에 붙이는 수
_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="tags")


class Site(NamedTuple):
    url: str
    title: str
    description: str = ""
    keywords: str = ""


def by_topic(url: str) -> list[str]:
    """인터넷에 접속하지 않고 아는 것"""
    topic = classify.group_topic(classify.site_of(url), [url])
    return [i18n.t(topic.name)] if topic else []


def look(url: str, title: str, allow_lan: bool) -> Site:
    found, description, keywords = favicons.facts(url, allow_lan)
    return Site(url, title or found, description, keywords)


def _said(word: str, text: str) -> bool:
    """영문은 낱말이 통째로 있을 때만 맞는 것으로 본다."""
    word = word.casefold()
    if len(word) < 2:
        return False
    return bool(re.search(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])", text)) if word.isascii() else word in text


def by_rule(site: Site, mine: list[str]) -> list[str]:
    about = " ".join((site.title, site.description)).casefold()
    words = tidy_tags([site.keywords])
    listed = {w.casefold() for w in words}
    used = [tag for tag in mine if tag.casefold() in listed or _said(tag, about)][:3]
    # 검색에 걸리려고 늘어놓은 말이 많으므로, 제목이나 설명에도 나오는 짧은 것만 쓴다.
    own = [w for w in words if len(w) <= 12 and w.casefold() != site.title.casefold() and _said(w, about)][:3]
    return tidy_tags([*by_topic(site.url), *used, *own])[:MOST]


def vocabulary(db: Session, user_id: int) -> list[str]:
    """이미 쓰고 있는 태그. 많이 쓴 것부터이며 히든 카테고리의 것은 넣지 않는다."""
    rows = db.scalars(select(Bookmark.tags).join(Category, Category.id == Bookmark.category_id)
                      .where(Bookmark.user_id == user_id, Bookmark.tags != "", Category.hidden.is_(False)))
    return [tag for tag, _ in Counter(t for row in rows for t in row.split(",")).most_common(60)]


def make(sites: list[Site], mine: list[str], target: ai.Target | None, seconds: int | None = None) -> tuple[list[list[str]], str]:
    """사이트마다 붙일 태그와, AI가 답하지 못했으면 그 까닭. 내부망 주소는 AI에 보내지 않는다."""
    made, error = [by_rule(s, mine) for s in sites], ""
    sent = [n for n, s in enumerate(sites) if target and not classify.is_private(classify.host_of(s.url))]
    if sent:
        facts = [{"address": classify.site_of(s.url), "title": s.title[:200], "description": s.description[:300]} for s in (sites[n] for n in sent)]
        try:
            for n, tags in zip(sent, ai.tags(target, facts, mine, i18n.NAMES[i18n.language.get()], seconds)):
                if tags:
                    made[n] = tidy_tags([*by_topic(sites[n].url), *(t[:30] for t in tags)])[:MOST]
        except ai.AiError as exc:
            error = str(exc)
    return made, error


def add(db: Session, user_id: int, before: dict[int, str], made: dict[int, list[str]]) -> dict[int, list[str]]:
    """있던 태그 뒤에 더한다. 그 사이 사용자가 태그를 고친 북마크는 건드리지 않는다. 더한 것만 돌려준다."""
    done = {}
    for id_, tags in made.items():
        now = tidy_tags([before[id_], *tags])
        text = ",".join(now)
        if text != before[id_] and db.execute(update(Bookmark).where(
                Bookmark.id == id_, Bookmark.user_id == user_id, Bookmark.tags == before[id_]).values(tags=text)).rowcount:
            done[id_] = now
    return done


def finish(bookmark_id: int) -> None:
    """새로 등록한 북마크 하나. 등록할 때 바로 붙인 태그에 더한다."""
    try:
        with SessionLocal() as db:
            row = db.get(Bookmark, bookmark_id)
            if not row or not row.tags_wanted or db.get(Category, row.category_id).hidden:
                return
            user_id, url, tags = row.user_id, row.url, row.tags
            title = "" if row.title_auto else row.title
            mine, allow_lan = vocabulary(db, user_id), get_bool(db, "allow_lan")
            target = ai.target(db) if ai.enabled(db) else None
        if target:
            try:
                ai_limit.hit(str(user_id))
            except HTTPException:
                target = None
        (made,), _ = make([look(url, title, allow_lan)], mine, target)
        with SessionLocal() as db:
            wanted = db.scalar(select(Bookmark.tags_wanted).where(Bookmark.id == bookmark_id, Bookmark.url == url))
            done = add(db, user_id, {bookmark_id: tags}, {bookmark_id: made}) if wanted else {}
            db.execute(update(Bookmark).where(Bookmark.id == bookmark_id).values(tags_wanted=False))
            db.commit()
        if done:
            changes.bump(user_id)
    except Exception:
        log.exception("태그를 붙이지 못함 (북마크 %s)", bookmark_id)


def enqueue(bookmark_id: int) -> Future:
    return _pool.submit(copy_context().run, finish, bookmark_id)  # 요청한 언어로 짓는다


def resume() -> None:
    with SessionLocal() as db:
        for bookmark_id in db.scalars(select(Bookmark.id).where(Bookmark.tags_wanted)):
            enqueue(bookmark_id)
