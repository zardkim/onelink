"""새 북마크가 들어갈 카테고리를 고른다. 내 북마크, 내장 규칙 순으로 보고 그래도 모르면 AI에 묻는다."""

import ipaddress
import re
from collections import Counter
from dataclasses import dataclass
from typing import NamedTuple
from urllib.parse import unquote, urlsplit

from .urls import ascii_host


class Choice(NamedTuple):
    category_id: int | None = None
    new_name: str | None = None
    source: str | None = None  # history, rule, ai


@dataclass(frozen=True)
class Topic:
    name: str
    # 사용자의 카테고리 이름에서 찾을 말. 네 글자 미만의 영문은 낱말이 똑같을 때만 맞는 것으로 본다.
    words: str
    sites: str = ""
    # 이 말로 시작하는 주소(news.example.com)
    prefixes: str = ""


TOPICS = [
    Topic("개발", "개발 코딩 프로그래밍 dev develop code coding programming",
          "github.com gitlab.com bitbucket.org stackoverflow.com developer.mozilla.org npmjs.com pypi.org docker.com "
          "python.org nodejs.org vuejs.org react.dev typescriptlang.org go.dev rust-lang.org kubernetes.io velog.io "
          "dev.to programmers.co.kr acmicpc.net leetcode.com codepen.io vercel.com netlify.com readthedocs.io",
          "developer developers docs api git gitlab gitea"),
    Topic("AI", "ai 인공지능 llm", "claude.ai claude.com anthropic.com openai.com chatgpt.com gemini.google.com "
          "perplexity.ai huggingface.co midjourney.com copilot.microsoft.com wrtn.ai"),
    Topic("뉴스", "뉴스 신문 언론 news", "news.naver.com news.daum.net news.google.com yna.co.kr chosun.com joongang.co.kr "
          "donga.com hani.co.kr khan.co.kr mk.co.kr hankyung.com sbs.co.kr ytn.co.kr kbs.co.kr jtbc.co.kr zdnet.co.kr "
          "etnews.com bbc.com bbc.co.uk cnn.com nytimes.com reuters.com theguardian.com news.ycombinator.com geeknews.io",
          "news"),
    Topic("쇼핑", "쇼핑 쇼핑몰 마켓 구매 shop shopping store", "coupang.com 11st.co.kr gmarket.co.kr auction.co.kr ssg.com "
          "shopping.naver.com smartstore.naver.com danawa.com enuri.com oliveyoung.co.kr musinsa.com 29cm.co.kr kurly.com "
          "aliexpress.com amazon.com amazon.co.jp ebay.com temu.com ikea.com daangn.com bunjang.co.kr yes24.com "
          "kyobobook.co.kr aladin.co.kr", "shop store shopping"),
    Topic("동영상", "동영상 영상 비디오 유튜브 방송 ott video media 엔터", "youtube.com youtu.be netflix.com tving.com wavve.com "
          "watcha.com disneyplus.com coupangplay.com twitch.tv chzzk.naver.com sooplive.co.kr vimeo.com laftel.net "
          "primevideo.com tv.naver.com"),
    Topic("음악", "음악 노래 music", "melon.com genie.co.kr bugs.co.kr music-flo.com vibe.naver.com spotify.com "
          "music.youtube.com soundcloud.com music.apple.com"),
    Topic("SNS", "sns 소셜 커뮤니티 social community", "facebook.com instagram.com x.com twitter.com threads.net threads.com "
          "tiktok.com linkedin.com reddit.com discord.com band.us cafe.naver.com cafe.daum.net clien.net ppomppu.co.kr "
          "dcinside.com fmkorea.com ruliweb.com theqoo.net blind.com teamblind.com pinterest.com quasarzone.com"),
    Topic("금융", "금융 은행 증권 투자 주식 재테크 finance bank", "kbstar.com shinhan.com wooribank.com hanabank.com "
          "kebhana.com nhbank.com ibk.co.kr kakaobank.com kbanknow.com tossbank.com toss.im finance.naver.com "
          "samsungpop.com kiwoom.com miraeasset.com upbit.com bithumb.com investing.com tradingview.com "
          "finance.yahoo.com hometax.go.kr paypal.com", "finance bank"),
    Topic("공공기관", "공공 정부 관공서 민원 행정", "gov.kr go.kr nhis.or.kr nps.or.kr"),
    Topic("교육", "교육 학습 공부 강의 학교 study learn education", "inflearn.com udemy.com coursera.org edx.org class101.net "
          "fastcampus.co.kr khanacademy.org duolingo.com ebs.co.kr kmooc.kr nomadcoders.co ac.kr edu", "learn edu"),
    Topic("여행", "여행 항공 숙박 호텔 travel trip", "yanolja.com goodchoice.kr airbnb.com airbnb.co.kr booking.com agoda.com "
          "hotels.com expedia.com tripadvisor.com skyscanner.co.kr skyscanner.net koreanair.com flyasiana.com letskorail.com "
          "srail.kr interpark.com", "travel"),
    Topic("지도", "지도 교통 길찾기 map maps", "map.naver.com map.kakao.com maps.google.com maps.app.goo.gl tmap.co.kr", "map maps"),
    Topic("업무 도구", "업무 협업 생산성 도구 문서 work tool tools office productivity", "notion.so notion.com notion.site slack.com "
          "trello.com atlassian.net atlassian.com asana.com figma.com miro.com docs.google.com drive.google.com "
          "sheets.google.com calendar.google.com office.com microsoft365.com dropbox.com zoom.us meet.google.com "
          "canva.com airtable.com linear.app"),
    Topic("메일", "메일 이메일 mail email", "mail.google.com mail.naver.com outlook.com outlook.live.com mail.daum.net "
          "mail.kakao.com proton.me", "mail webmail"),
    Topic("게임", "게임 game games gaming", "steampowered.com steamcommunity.com epicgames.com playstation.com xbox.com "
          "nintendo.com nintendo.co.kr nexon.com plaync.com inven.co.kr op.gg battle.net leagueoflegends.com roblox.com"),
    Topic("검색", "검색 포털 search portal", "naver.com google.com google.co.kr daum.net bing.com duckduckgo.com zum.com nate.com"),
    Topic("사전", "사전 참고 자료 백과 번역 reference dictionary wiki", "wikipedia.org namu.wiki dict.naver.com papago.naver.com "
          "translate.google.com deepl.com", "wiki dict"),
]
LAN = Topic("내부망", "내부망 내부 집 우리집 서버 홈서버 홈랩 공유기 nas server home homelab lan network")
_SITES = {site: topic for topic in TOPICS for site in topic.sites.split()}
_PREFIXES = {prefix: topic for topic in TOPICS for prefix in topic.prefixes.split()}


def host_of(url: str) -> str:
    return ascii_host(urlsplit(url).hostname or "").removeprefix("www.")


def is_private(host: str) -> bool:
    """집이나 회사 안에서만 통하는 주소. AI로 보내지 않는다."""
    try:
        return not ipaddress.ip_address(host.strip("[]")).is_global
    except ValueError:
        return "." not in host or host.endswith((".local", ".lan", ".home", ".internal", ".intranet", ".corp", ".home.arpa", ".localhost", ".test"))


def _topic(host: str) -> Topic | None:
    if is_private(host):
        return LAN
    labels = host.split(".")
    for start in range(len(labels)):  # 긴 이름부터: news.naver.com이 naver.com보다 먼저다
        suffix = ".".join(labels[start:])
        # 포털과 구글은 하위 주소마다 다른 서비스라, 목록에 없는 하위 주소는 모르는 것으로 둔다.
        if suffix in _SITES and not (start and _SITES[suffix].name == "검색"):
            return _SITES[suffix]
    return _PREFIXES.get(labels[0]) if len(labels) > 2 else None


def _matches(topic: Topic, name: str) -> int:
    """카테고리 이름이 주제와 맞는 정도. 0이면 맞지 않는다."""
    name = name.lower()
    tokens = re.findall(r"[a-z0-9]+|[가-힣]+", name)
    best = 0
    for word in topic.words.split():
        loose = len(word) >= 4 if word.isascii() else len(word) >= 2
        if word in tokens or (loose and word in name):
            best = max(best, len(word) * 100 - len(name))
    return max(best, 0)


_VAGUE = re.compile(r"미분류|분류 ?안|가져온|기타|임시|나중에|북마크|즐겨찾기|bookmark|import|uncategori[sz]ed|unsorted|"
                    r"favou?rites|read later|\b(misc|other|others|etc|temp|inbox)\b", re.I)


def is_vague(name: str) -> bool:
    """주제가 아니라 아직 정리하지 않은 것을 모아 둔 이름"""
    return bool(_VAGUE.search(name))


def fits(url: str, name: str) -> bool:
    topic = _topic(host_of(url))
    return bool(topic and _matches(topic, name))


def by_rules(url: str, categories: dict[int, str], same_host: list[int]) -> Choice:
    """same_host는 같은 사이트의 내 북마크가 들어 있는 카테고리 번호들."""
    if same_host:
        (top, count), *_ = Counter(same_host).most_common(1)
        if count * 2 > len(same_host):
            return Choice(top, None, "history")
    topic = _topic(host_of(url))
    if not topic:
        return Choice()
    scores = {id_: _matches(topic, name) for id_, name in categories.items()}
    best = max(scores, key=scores.__getitem__, default=None)
    return Choice(best, None, "rule") if best is not None and scores[best] else Choice(None, topic.name, "rule")


def public_part(url: str) -> str:
    """AI에 보낼 주소. 검색어나 토큰이 들어 있을 수 있는 뒷부분은 뺀다."""
    return (host_of(url) + unquote(urlsplit(url).path))[:300].rstrip("/")
