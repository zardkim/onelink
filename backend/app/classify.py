"""새 북마크가 들어갈 카테고리를 고른다. 주소 묶음, 같은 사이트의 내 북마크, 앱의 사이트 목록 순으로 보고 그래도 모르면 AI에 묻는다."""

import ipaddress
import re
from collections import Counter
from dataclasses import dataclass
from typing import NamedTuple
from urllib.parse import urlsplit

from publicsuffixlist import PublicSuffixList

from .urls import ascii_host


class Choice(NamedTuple):
    category_id: int | None = None
    new_name: str | None = None
    source: str | None = None  # history, rule, ai


@dataclass(frozen=True)
class Topic:
    name: str
    about: str  # AI에 알려 줄 범위
    # 사용자의 카테고리 이름에서 찾을 말. 네 글자 미만의 영문은 낱말이 똑같을 때만 맞는 것으로 본다.
    words: str
    sites: str = ""
    # 이 말로 시작하는 주소(news.example.com)
    prefixes: str = ""


# 분류는 이 목록이 전부다. AI도 새 이름을 짓지 않고 여기서 고른다. 늘리면 다시 잘게 나뉘므로 넓게 유지한다.
TOPICS = [
    Topic("AI", "챗봇, AI 에이전트, AI 앱·웹사이트 빌더, AI로 만드는 이미지·음성·영상·음악, 모델", "ai 인공지능 llm 챗봇",
          "claude.ai claude.com anthropic.com openai.com chatgpt.com gemini.google.com aistudio.google.com "
          "notebooklm.google.com copilot.microsoft.com perplexity.ai huggingface.co midjourney.com wrtn.ai ollama.com "
          "deepseek.com mistral.ai x.ai grok.com poe.com openrouter.ai lmstudio.ai cursor.com v0.app lovable.dev bolt.new "
          "elevenlabs.io runwayml.com suno.com civitai.com replicate.com langchain.com crewai.com stability.ai"),
    Topic("개발", "프로그래밍, 코드 저장소, 데이터베이스, 개발 문서와 도구, 클라우드 호스팅", "개발 코딩 프로그래밍 dev develop code coding programming",
          "github.com gitlab.com bitbucket.org stackoverflow.com developer.mozilla.org npmjs.com pypi.org docker.com "
          "python.org nodejs.org vuejs.org react.dev typescriptlang.org go.dev rust-lang.org kubernetes.io velog.io "
          "dev.to programmers.co.kr acmicpc.net leetcode.com codepen.io vercel.com netlify.com readthedocs.io "
          "learn.microsoft.com console.cloud.google.com cloud.google.com firebase.google.com aws.amazon.com "
          "developer.apple.com tailwindcss.com jetbrains.com code.visualstudio.com postman.com",
          "developer developers git gitlab gitea"),
    Topic("디자인", "이미지, 아이콘, 글꼴, 색상, 디자인 자료와 도구", "디자인 이미지 아이콘 폰트 글꼴 design icons fonts",
          "figma.com canva.com dribbble.com behance.net unsplash.com pexels.com pixabay.com freepik.com flaticon.com "
          "fontawesome.com fonts.google.com noonnu.cc adobe.com coolors.co pinterest.com"),
    Topic("서버·NAS", "NAS, 홈서버, 직접 설치해 쓰는 서버 프로그램, 네트워크, 공유기",
          "서버 홈서버 홈랩 공유기 내부망 네트워크 nas server home homelab lan network",
          "synology.com synology.me myds.me qnap.com iptime.org iptime.com duckdns.org proxmox.com truenas.com unraid.net "
          "nginxproxymanager.com portainer.io tailscale.com jellyfin.org plex.tv home-assistant.io cloudflare.com"),
    Topic("뉴스", "신문, 방송 뉴스, 기술 소식", "뉴스 신문 언론 news",
          "news.naver.com news.daum.net news.google.com yna.co.kr chosun.com joongang.co.kr "
          "donga.com hani.co.kr khan.co.kr mk.co.kr hankyung.com sbs.co.kr ytn.co.kr kbs.co.kr jtbc.co.kr zdnet.co.kr "
          "etnews.com bbc.com bbc.co.uk cnn.com nytimes.com reuters.com theguardian.com ycombinator.com geeknews.io hada.io",
          "news"),
    Topic("쇼핑", "물건을 파는 온라인 상점, 가격 비교, 중고 거래, 서점", "쇼핑 쇼핑몰 마켓 구매 shop shopping store",
          "coupang.com 11st.co.kr gmarket.co.kr auction.co.kr ssg.com "
          "shopping.naver.com smartstore.naver.com danawa.com enuri.com oliveyoung.co.kr musinsa.com 29cm.co.kr kurly.com "
          "aliexpress.com amazon.com amazon.co.jp ebay.com temu.com ikea.com daangn.com bunjang.co.kr yes24.com "
          "kyobobook.co.kr aladin.co.kr compuzone.co.kr", "shop store shopping"),
    Topic("금융", "은행, 카드, 보험, 주식, 가상자산", "금융 은행 증권 투자 주식 재테크 카드 finance bank",
          "kbstar.com kbcard.com shinhan.com shinhancard.com samsungcard.com hyundaicard.com wooribank.com hanabank.com "
          "kebhana.com nhbank.com ibk.co.kr kakaobank.com kbanknow.com tossbank.com toss.im finance.naver.com "
          "samsungpop.com kiwoom.com miraeasset.com upbit.com bithumb.com investing.com tradingview.com "
          "finance.yahoo.com paypal.com", "finance bank"),
    Topic("공공기관", "정부, 지방자치단체, 민원, 세금, 연금, 사회보험, 우체국", "공공 정부 관공서 민원 행정 세금 government", "gov.kr go.kr nhis.or.kr nps.or.kr"),
    Topic("동영상", "영상, 방송 다시 보기, OTT, 영화와 극장", "동영상 영상 비디오 유튜브 방송 영화 ott video media 엔터",
          "youtube.com youtu.be netflix.com tving.com wavve.com "
          "watcha.com disneyplus.com coupangplay.com twitch.tv chzzk.naver.com sooplive.co.kr vimeo.com laftel.net "
          "primevideo.com tv.naver.com tv.apple.com"),
    Topic("음악", "음악 감상, 악보, 라디오", "음악 노래 music", "melon.com genie.co.kr bugs.co.kr music-flo.com vibe.naver.com "
          "spotify.com soundcloud.com music.apple.com"),
    Topic("커뮤니티", "SNS, 게시판, 동호회, 채팅", "커뮤니티 sns 소셜 카페 social community",
          "facebook.com instagram.com x.com twitter.com threads.net threads.com "
          "tiktok.com linkedin.com reddit.com discord.com band.us cafe.naver.com cafe.daum.net clien.net ppomppu.co.kr "
          "dcinside.com fmkorea.com ruliweb.com theqoo.net blind.com teamblind.com quasarzone.com"),
    Topic("교육", "강의와 강연, 학교, 어학, 사전, 백과", "교육 학습 공부 강의 학교 사전 백과 study learn education dictionary wiki",
          "inflearn.com udemy.com coursera.org edx.org class101.net fastcampus.co.kr khanacademy.org duolingo.com ebs.co.kr "
          "kmooc.kr nomadcoders.co ac.kr edu wikipedia.org namu.wiki dict.naver.com papago.naver.com translate.google.com "
          "deepl.com", "learn edu wiki dict"),
    Topic("여행", "항공사, 버스와 기차 예매, 숙박, 관광, 지도", "여행 항공 숙박 호텔 지도 교통 길찾기 travel trip map maps",
          "yanolja.com goodchoice.kr airbnb.com airbnb.co.kr booking.com agoda.com "
          "hotels.com expedia.com tripadvisor.com skyscanner.co.kr skyscanner.net koreanair.com flyasiana.com letskorail.com "
          "srail.kr interpark.com map.naver.com map.kakao.com maps.google.com maps.app.goo.gl tmap.co.kr", "travel map maps"),
    Topic("요리·건강", "조리법, 맛집과 음식점, 배달, 운동, 병원, 약", "요리 음식 레시피 맛집 건강 운동 병원 의료 cook food recipe health fitness",
          "10000recipe.com allrecipes.com baemin.com yogiyo.co.kr catchtable.co.kr hidoc.co.kr goodoc.co.kr"),
    Topic("게임", "게임, 게임 정보와 상점", "게임 game games gaming",
          "steampowered.com steamcommunity.com epicgames.com playstation.com xbox.com "
          "nintendo.com nintendo.co.kr nexon.com plaync.com inven.co.kr op.gg battle.net leagueoflegends.com roblox.com"),
    Topic("업무 도구", "문서와 PDF, 메모, 할 일, 협업, 메일, 일정, 파일 보관과 전송, 검색 포털", "업무 협업 생산성 문서 메일 이메일 검색 포털 work office productivity mail email search portal",
          "notion.so notion.com slack.com "
          "trello.com atlassian.net atlassian.com asana.com miro.com docs.google.com drive.google.com "
          "sheets.google.com calendar.google.com office.com microsoft365.com dropbox.com zoom.us meet.google.com "
          "airtable.com linear.app mail.google.com mail.naver.com outlook.com outlook.live.com mail.daum.net "
          "mail.kakao.com proton.me naver.com google.com google.co.kr daum.net bing.com duckduckgo.com zum.com nate.com",
          "mail webmail"),
]
OTHER = "기타"  # AI가 고르지 못했다는 답. 카테고리로 만들지 않는다.
_BY_NAME = {topic.name: topic for topic in TOPICS}
LAN = _BY_NAME["서버·NAS"]
_SITES = {site: topic for topic in TOPICS for site in topic.sites.split()}
_PREFIXES = {prefix: topic for topic in TOPICS for prefix in topic.prefixes.split()}
# 하위 주소마다 다른 서비스인 곳. 하나로 묶으면 메일과 지도가 같은 카테고리에 들어간다.
PORTALS = set("naver.com daum.net kakao.com nate.com zum.com google.com google.co.kr microsoft.com live.com yahoo.com "
              "apple.com amazon.com".split())
# 하위 주소마다 주인이 다른 곳. 공개 접미사 목록에 없는 것만 적는다.
HOSTING = set("tistory.com wordpress.com wixsite.com modoo.at iptime.org synology.me myds.me".split())
_suffixes = PublicSuffixList()


def site_of(url: str) -> str:
    """함께 분류할 묶음의 이름. aa.b.com과 cc.b.com은 b.com이다."""
    host = host_of(url)
    if is_private(host):
        return host
    try:
        ipaddress.ip_address(host.strip("[]"))
        return host
    except ValueError:
        site = _suffixes.privatesuffix(host) or host
    if site in HOSTING:  # me.tistory.com의 주인은 me다. a.me.iptime.org도 me.iptime.org로 묶는다
        return ".".join(host.split(".")[-site.count(".") - 2:])
    return host if site in PORTALS else site


def host_of(url: str) -> str:
    return ascii_host(urlsplit(url).hostname or "").removeprefix("www.")


def is_private(host: str) -> bool:
    """집이나 회사 안에서만 통하는 주소. AI로 보내지 않는다."""
    try:
        return not ipaddress.ip_address(host.strip("[]")).is_global
    except ValueError:
        return "." not in host or host.endswith((".local", ".lan", ".home", ".internal", ".intranet", ".corp", ".home.arpa", ".localhost", ".test"))


def topic(url: str) -> Topic | None:
    """AI 없이 알 수 있는 주제"""
    host = host_of(url)
    if is_private(host):
        return LAN
    labels = host.split(".")
    for start in range(len(labels)):  # 긴 이름부터: news.naver.com이 naver.com보다 먼저다
        suffix = ".".join(labels[start:])
        if suffix in _SITES and not (start and suffix in PORTALS):  # 포털의 모르는 하위 주소는 모르는 것으로 둔다
            return _SITES[suffix]
    if len(labels) > 2 and labels[0] in _PREFIXES:
        return _PREFIXES[labels[0]]
    return _BY_NAME["AI"] if labels[-1] == "ai" else None


def group_topic(site: str, urls: list[str]) -> Topic | None:
    """묶음의 주제. 사이트 자체를 알면 그것을, 모르면 하위 주소들이 가장 많이 가리키는 것을 쓴다."""
    found = Counter(t.name for url in urls if (t := topic(url)))
    return topic(f"https://{site}/") or (_BY_NAME[found.most_common(1)[0][0]] if found else None)


def topic_of(name: str) -> Topic | None:
    """카테고리 이름이 뜻하는 주제. 없으면 사용자가 자기 기준으로 만든 카테고리다."""
    name = name.lower()
    if is_vague(name) or is_site(name):
        return None
    tokens = re.findall(r"[a-z0-9]+|[가-힣]+", name)
    if "ai" in tokens:  # "AI Design Tools"도 AI다
        return _BY_NAME["AI"]
    best, size = None, 0
    for each in TOPICS:
        for word in (each.name.lower(), *each.words.split()):
            loose = len(word) >= 4 if word.isascii() else len(word) >= 2
            if len(word) > size and (word in tokens or (loose and word in name)):
                best, size = each, len(word)
    return best


_VAGUE = re.compile(r"미분류|분류 ?안|가져온|기타|임시|나중에|북마크|즐겨찾기|bookmark|import|uncategori[sz]ed|unsorted|"
                    r"favou?rites|read later|\b(misc|other|others|etc|temp|inbox)\b", re.I)


def is_vague(name: str) -> bool:
    """주제가 아니라 아직 정리하지 않은 것을 모아 둔 이름"""
    return bool(_VAGUE.search(name))


_BLAND = re.compile(r"(홈|메인|로그인|홈페이지|index|home|main|login|log in|sign in|welcome|untitled|new tab|새 탭)?[\s.!-]*", re.I)


def is_bland(title: str) -> bool:
    """무슨 사이트인지 알 수 없는 제목"""
    return bool(_BLAND.fullmatch(title.strip()))


def is_site(name: str) -> bool:
    """주소 묶음으로 만든 카테고리의 이름(aa.com)"""
    return bool(re.fullmatch(r"[\w-]+(\.[\w-]+)+", name.strip()))


def site_category(site: str, categories: dict[int, str], inside: dict[int, set[str]]) -> int | None:
    """이 사이트만 모아 둔 카테고리. 이름을 "우리 회사"처럼 바꿨어도 이 사이트만 들어 있으면 알아본다."""
    named = next((i for i, n in categories.items() if n.casefold() == site.casefold()), None)
    return named or next((i for i in own(categories) if inside.get(i) == {site}), None)


def own(categories: dict[int, str]) -> dict[int, str]:
    """사용자가 자기 기준으로 만든 카테고리("우리 가족")"""
    return {i: n for i, n in categories.items() if not is_vague(n) and not is_site(n) and not topic_of(n)}


def options(categories: dict[int, str]) -> dict[str, str]:
    """AI가 고를 수 있는 분류와 그 설명"""
    mine = dict.fromkeys(list(own(categories).values())[:30], "사용자가 직접 만든 분류. 이름과 분명히 맞는 사이트만")
    return {t.name: t.about for t in TOPICS} | mine | {OTHER: "위의 어디에도 맞지 않음"}


def place(name: str, categories: dict[int, str], counts: Counter, source: str) -> Choice:
    """주제나 내 카테고리의 이름을 실제 카테고리로 바꾼다. 같은 주제가 여럿이면 북마크가 가장 많은 것으로 모은다."""
    if name in _BY_NAME:
        same = [i for i, n in categories.items() if topic_of(n) is _BY_NAME[name]]
    else:
        same = [i for i, n in categories.items() if n == name]
    if same:
        return Choice(max(same, key=lambda i: counts[i]), None, source)
    return Choice(None, name, source) if name in _BY_NAME else Choice()


def majority(ids: list[int], categories: dict[int, str]) -> int | None:
    """같은 사이트의 북마크가 절반 넘게 모여 있는 카테고리. 정리하지 않은 것을 모아 둔 곳은 세지 않는다."""
    ids = [i for i in ids if i in categories and not is_vague(categories[i])]
    top = Counter(ids).most_common(1)
    return top[0][0] if top and top[0][1] * 2 > len(ids) else None
