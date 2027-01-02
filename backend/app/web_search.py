"""관리자가 연결한 SearXNG로 웹을 찾는다. 결과를 구글과 네이버로 나누어 보여 주려고 한 곳씩 묻는다.

찾는 말은 로그와 DB에 남기지 않는다.
"""

import json
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode, urlsplit, urlunsplit

from . import urls
from .safe_http import Blocked, FetchError, fetch
from .settings import get_text

SETTING = "searxng_url"
MOST = 8
LIMIT = 3_000_000
# SearXNG의 엔진 이름. google은 자주 막혀서 기본으로 꺼져 있고, 대신 google cse가 켜져 있다.
ENGINES = {"google": ("google cse", "google"), "naver": ("naver",)}
NAMES = {"google": "구글", "naver": "네이버"}


class WebSearchError(Exception):
    pass


def address(db) -> str:
    return get_text(db, SETTING) or ""


def clean_url(raw: str) -> str:
    """검색 화면의 주소를 그대로 붙여 넣어도 되게 맨 앞 주소만 남긴다."""
    parts = urlsplit(urls.clean(raw))
    path = parts.path.rstrip("/").removesuffix("/search").rstrip("/")
    return urlunsplit((parts.scheme.lower(), parts.netloc, path, "", ""))


def _ask(base: str, engine: str, text: str) -> dict:
    query = urlencode({"q": text, "format": "json", "engines": ",".join(ENGINES[engine])})
    try:
        # 관리자가 정한 주소라 내부망 접속 설정과 상관없이 접속한다.
        got = fetch(f"{base}/search?{query}", allow_lan=True, limit=LIMIT, accept="application/json", seconds=15)
    except Blocked as exc:
        raise WebSearchError("SearXNG가 OneLink와 같은 장비에 있으면 localhost 대신 host.docker.internal을 적어 주세요.") from exc
    except FetchError as exc:
        raise WebSearchError("SearXNG에 접속할 수 없습니다. 주소와 네트워크 연결을 확인해 주세요.") from exc
    if got.status == 403:
        raise WebSearchError("SearXNG가 요청을 거부했습니다. settings.yml의 search.formats에 json을 넣고 다시 시작해 주세요.")
    if got.status == 429:
        raise WebSearchError("SearXNG가 요청을 제한했습니다. SearXNG의 limiter 설정을 확인해 주세요.")
    try:
        data = json.loads(got.body) if got.status == 200 else None
    except ValueError:
        data = None
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise WebSearchError("SearXNG의 답이 아닙니다. 주소를 확인하고, 앞에 로그인 화면이 있으면 OneLink가 바로 접속할 수 있는 주소를 적어 주세요.")
    return data


def _is_web(url) -> bool:
    try:
        return bool(urls.clean(url)) and "://" in url
    except (urls.InvalidUrl, AttributeError, TypeError):
        return False


def search(base: str, engine: str, text: str) -> list[dict]:
    """한 곳에서 찾은 결과. 못 찾은 것과 막힌 것을 구분해 막혔으면 WebSearchError로 알린다."""
    data, names = _ask(base, engine, text), ENGINES[engine]
    rows = [r for r in data["results"] if isinstance(r, dict)]
    found = [r for r in rows if r.get("engine") in names and _is_web(r.get("url"))]
    if not found:
        if any(isinstance(f, list) and f and f[0] in names for f in data.get("unresponsive_engines") or []):
            raise WebSearchError(f"SearXNG가 {NAMES[engine]}에서 결과를 받지 못했습니다. 잠시 막힌 것일 수 있습니다.")
        if rows:  # 없는 엔진을 적으면 SearXNG는 기본 엔진으로 찾는다
            raise WebSearchError(f"이 SearXNG에는 {NAMES[engine]} 엔진이 없습니다.")
    return [{"title": str(r.get("title") or r["url"])[:300], "url": r["url"], "text": str(r.get("content") or "")[:300]}
            for r in found[:MOST]]


def check(base: str) -> list[dict]:
    """한 곳이라도 되면 연결된 것으로 본다."""
    def one(engine: str) -> dict:
        try:
            return {"engine": engine, "count": len(search(base, engine, "OneLink")), "error": ""}
        except WebSearchError as exc:
            return {"engine": engine, "count": 0, "error": str(exc)}

    with ThreadPoolExecutor(len(ENGINES)) as pool:
        result = list(pool.map(one, ENGINES))
    if all(r["error"] for r in result):
        raise WebSearchError(result[0]["error"])
    return result
