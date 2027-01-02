import json
import re
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, PlainSerializer, StringConstraints, field_validator

from . import urls


def _username(value: str) -> str:
    if not re.fullmatch(r"[\w.-]{2,32}", value):
        raise ValueError("아이디는 2~32자의 글자, 숫자, 점, 밑줄, 빼기만 쓸 수 있습니다.")
    return value


def _app_url(value: str) -> str:
    """앱을 여는 주소. 브라우저가 화면 안에서 실행하거나 여는 주소는 받지 않는다."""
    scheme = re.fullmatch(r"([a-z][a-z0-9+.-]*):[^\s\x00-\x1f\x7f]*", value, re.IGNORECASE)
    if value and (not scheme or scheme[1].lower() in WEB_SCHEMES):
        raise ValueError("앱 주소는 youtube:// 같은 형식으로 적어 주세요.")
    return value


WEB_SCHEMES = {"http", "https", "ws", "wss", "ftp", "javascript", "vbscript", "data", "blob", "file", "filesystem", "about", "view-source"}
UtcTime = Annotated[datetime, PlainSerializer(lambda t: t.isoformat(timespec="seconds") + "Z", return_type=str)]
Space = Literal["personal", "work"]


def tidy_tags(tags: list[str]) -> list[str]:
    """앞의 #과 겹치는 것을 없앤다. 대소문자만 다르면 먼저 적은 것을 남긴다."""
    seen: dict[str, str] = {}
    for part in ",".join(tags).split(","):
        if tag := " ".join(part.split()).lstrip("#").strip()[:30].strip():
            seen.setdefault(tag.casefold(), tag)
    return list(seen.values())[:20]


OpenIn = Literal["ask", "app", "web"]
Username = Annotated[str, StringConstraints(strip_whitespace=True), AfterValidator(_username)]
Password = Annotated[str, Field(min_length=10, max_length=128)]
Color = Annotated[str, Field(pattern=r"^#[0-9a-fA-F]{6}$")]
# 비어 있으면 보통 폴더. 이름의 목록은 화면이 갖고 있다.
FolderIcon = Annotated[str, Field(pattern=r"^([a-z0-9-]{0,32}|img:[0-9a-f]{64})$")]
Tags = Annotated[list[Annotated[str, Field(max_length=100)]], Field(max_length=100), AfterValidator(tidy_tags)]
CategoryName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]
Url = Annotated[str, AfterValidator(urls.clean)]
AppUrl = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000), AfterValidator(_app_url)]


class In(BaseModel):
    model_config = ConfigDict(extra="ignore")


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Login(In):
    username: Annotated[str, Field(max_length=64)]
    password: Annotated[str, Field(max_length=128)]


class SignUp(In):
    username: Username
    password: Password


class Setup(SignUp):
    signup_enabled: bool = False


class PasswordChange(In):
    current: Annotated[str, Field(max_length=128)]
    new: Password


class UserOut(Out):
    id: int
    username: str
    role: Literal["admin", "user"]
    is_active: bool


class Me(UserOut):
    theme: str
    language: str
    work_enabled: bool
    auto_category: bool
    track_visits: bool
    auto_tags: bool
    desktop: str
    wallpaper: str
    # 올린 사진의 해시. 없으면 null
    photo: str | None


class MySettings(In):
    language: Annotated[str, Field(pattern=r"^(system|[a-z]{2,3})$")] | None = None
    theme: Annotated[str, Field(pattern=r"^[a-z0-9-]{1,32}$")] | None = None
    work_enabled: bool | None = None
    auto_category: bool | None = None
    track_visits: bool | None = None
    auto_tags: bool | None = None
    desktop: Literal["mac", "windows"] | None = None
    wallpaper: Annotated[str, Field(pattern=r"^[a-z0-9-]{1,32}$")] | None = None


class UserCreate(SignUp):
    role: Literal["admin", "user"] = "user"


class UserUpdate(In):
    role: Literal["admin", "user"] | None = None
    is_active: bool | None = None
    password: Password | None = None


class ServerSettings(In):
    signup_enabled: bool
    allow_lan: bool
    # 자동 검사 주기(시간). 0이면 끈다.
    check_hours: Literal[0, 1, 6, 24]
    site_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)] | None = None
    apps_update: bool | None = None  # 새 앱 목록을 저절로 받을지
    backup_every: Literal[0, 1, 7, 30] | None = None
    backup_day: Annotated[int, Field(ge=0, le=31)] | None = None
    backup_minute: Annotated[int, Field(ge=0, le=1439)] | None = None


class BackupFile(BaseModel):
    name: str
    at: UtcTime
    kind: str
    size: int


class BackupStatus(BaseModel):
    items: list[BackupFile]
    error: str
    next: UtcTime | None
    zone: str


class AppGroup(BaseModel):
    group: str
    icon: str
    color: str
    apps: list[list[str]]


class AppList(BaseModel):
    revision: int
    updated: str
    groups: list[AppGroup]


class AppListStatus(BaseModel):
    count: int
    revision: int
    updated: str
    checked_at: UtcTime | None
    error: str


class AppReportIn(In):
    address: Annotated[str, StringConstraints(max_length=2000), AfterValidator(_app_url)]
    name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=60)] = ""
    device: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] = ""


class AppReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    address: str
    name: str
    device: str
    count: int
    last_at: UtcTime


class Spot(BaseModel):
    """바탕화면에서의 자리. 폴더가 시작하는 변과 위쪽에서 잰 거리"""
    x: Annotated[float, Field(ge=0, le=20000, allow_inf_nan=False)]
    y: Annotated[float, Field(ge=0, le=20000, allow_inf_nan=False)]


class DeskIn(In):
    """바꾼 것만. 자리가 null이면 저절로 놓는다."""
    spots: Annotated[dict[Annotated[str, Field(pattern=r"^[cb][0-9]{1,18}$")], Spot | None], Field(max_length=5000)] = {}
    favorites: bool | None = None


class LayoutIn(In):
    """기기 하나의 화면 배치. 내용은 화면만 읽으므로 크기만 본다."""
    device: Annotated[str, StringConstraints(pattern=r"^[a-z0-9]{8,32}$")]
    kind: Literal["desk", "phone"]
    data: dict

    @field_validator("data")
    @classmethod
    def _small(cls, value: dict) -> dict:
        if len(json.dumps(value)) > 300_000:
            raise ValueError("화면 배치가 너무 큽니다.")
        return value


class LayoutOut(BaseModel):
    data: dict | None
    # 이 기기에서 저장한 것인지. 아니면 같은 종류의 다른 기기에서 가장 최근에 저장한 것이다.
    own: bool


# newest는 추가한 날짜
Sort = Literal["manual", "name", "newest", "visits"]
Pin = Annotated[str, Field(pattern=r"^[0-9]{6}$")]


class CategoryCreate(In):
    name: CategoryName
    color: Color
    icon: FolderIcon = ""
    space: Space = "personal"


class CategoryUpdate(In):
    name: CategoryName | None = None
    color: Color | None = None
    icon: FolderIcon | None = None
    space: Space | None = None
    sort: Sort | None = None
    # 비워 두고 sort만 바꾸면 이름은 오름차순, 나머지는 내림차순
    descending: bool | None = None


class IconLink(In):
    url: Url


class CategoryOrder(In):
    space: Space
    ids: list[int]


class CategorySort(In):
    space: Space
    sort: Sort
    descending: bool | None = None


class PinOpen(In):
    pin: Pin


class PinSet(In):
    pin: Pin
    # 번호를 잊었을 때 계정 비밀번호로 새로 정한다
    password: Annotated[str, Field(max_length=128)] = ""


class CategoryOut(Out):
    id: int
    space: Space
    name: str
    color: str
    icon: str
    sort: Sort
    descending: bool
    hidden: bool
    has_pin: bool
    # 히든 카테고리를 이 화면에서 열어 두었는지
    open: bool = False


class BookmarkCreate(In):
    category_id: int
    url: Url
    title: Title = ""
    is_favorite: bool = False
    icon_url: str | None = None
    app_url: AppUrl = ""
    tags: Tags = []
    open_in: OpenIn = "ask"


class SuggestRequest(In):
    url: Url
    title: Title = ""
    space: Space = "personal"
    ask: bool = False


class Suggestion(BaseModel):
    category_id: int | None
    new_name: str | None
    source: Literal["history", "rule", "ai"] | None
    can_ask: bool = False


class TagSuggest(In):
    url: Url
    title: Title = ""


class TagList(BaseModel):
    tags: list[str]


class TagRun(In):
    ids: Annotated[list[int], Field(min_length=1, max_length=20)]
    ask: bool = True  # AI가 켜져 있으면 물어볼지


class TagItem(In):
    id: int
    tags: Tags


class TagItems(In):
    items: Annotated[list[TagItem], Field(max_length=10000)]


class Tagged(BaseModel):
    items: list[TagItem]  # 태그가 늘어난 것만
    error: str  # AI가 답하지 못한 까닭


class Organizer(BaseModel):
    ai: str | None  # 켜져 있는 AI의 이름
    parallel: int
    batch: int  # AI에게 한 번에 물어볼 사이트 수


class PlanRequest(In):
    space: Space
    category_id: int | None = None  # 한 카테고리만 정리할 때
    together: Annotated[int, Field(ge=0, le=100)] = 2  # 같은 사이트가 이만큼 있으면 그 주소의 카테고리로 모은다. 0이면 모으지 않는다


class Placed(BaseModel):
    """둘 다 비어 있으면 정하지 못한 것"""
    category_id: int | None
    new_name: str | None


class SiteGroup(Placed):
    site: str
    ids: list[int]
    ask: bool  # AI에게 물어야 하는지
    by_site: bool  # 주소로 모은 것인지


class Plan(BaseModel):
    groups: list[SiteGroup]
    kept: list[int]  # 사용자가 자기 기준으로 만들어 건드리지 않는 카테고리
    names: list[str]  # 새로 만들 수 있는 카테고리 이름


class AskRequest(In):
    space: Space
    groups: Annotated[list[Annotated[list[int], Field(min_length=1, max_length=5000)]], Field(min_length=1, max_length=20)]


class Move(In):
    """category_id로 옮기거나, name으로 카테고리를 만들어 옮긴다."""
    category_id: int | None = None
    name: CategoryName | None = None
    color: Color = "#2f6fde"
    ids: Annotated[list[int], Field(min_length=1, max_length=5000)]


class Moves(In):
    space: Space
    moves: Annotated[list[Move], Field(max_length=500)]
    remove: Annotated[list[int], Field(max_length=500)] = []  # 옮긴 뒤 비어 있으면 지울 카테고리


class Moved(BaseModel):
    moved: int
    removed: int


class AiTarget(In):
    provider: Annotated[str, Field(max_length=20)]
    model: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200, pattern=r"^[\w.:/@+-]*$")] = ""
    api_key: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300, pattern=r"^[\x21-\x7e]*$")] = ""
    url: Annotated[str, Field(max_length=300)] = ""


class AiProvider(BaseModel):
    id: str
    name: str
    model: str
    url: str
    has_key: bool
    key_lost: bool  # 저장했지만 이 서버에서 풀 수 없다
    models: list[dict[str, str]]


class AiSettings(BaseModel):
    enabled: bool
    provider: str
    providers: list[AiProvider]
    last_error: str


class DownloadRequest(In):
    server: Annotated[str, Field(max_length=300)]


class PairRequest(In):
    code: Annotated[str, Field(max_length=40)]
    name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] = ""


class TokenOut(Out):
    id: int
    name: str
    created_at: UtcTime
    last_used_at: UtcTime | None


class ExtensionSession(BaseModel):
    username: str
    theme: str
    work_enabled: bool
    latest_version: str


class ImportResult(BaseModel):
    added: int
    duplicates: int
    skipped: int
    categories: int
    moved: int  # 이미 있던 북마크 중 파일의 폴더로 옮긴 것
    removed: int  # 옮기고 나서 비어 지운 카테고리


class BookmarkUpdate(In):
    category_id: int | None = None
    url: Url | None = None
    title: Title | None = None
    is_favorite: bool | None = None
    check_enabled: bool | None = None
    limited_ok: bool | None = None
    app_url: AppUrl | None = None
    tags: Tags | None = None
    open_in: OpenIn | None = None


class BookmarkOrder(In):
    category_id: int
    ids: list[int]


class BookmarkOut(BaseModel):
    id: int
    category_id: int
    title: str
    url: str
    icon: str | None
    is_favorite: bool
    pending: bool
    check_enabled: bool
    state: Literal["ok", "limited", "gone", "down", "unknown"]
    # 제한된 사이트지만 사용자가 정상이라고 확인해 state가 ok로 나간다
    confirmed: bool
    reason: str
    # 한 번 실패해 잠시 뒤 다시 확인할 예정
    retrying: bool
    checked_at: UtcTime | None
    last_visited_at: UtcTime | None
    # 지금 시각으로 환산한 방문 점수
    visits: float
    app_url: str
    tags: list[str]
    open_in: OpenIn


class Board(BaseModel):
    rev: str
    apps: int  # 휴대폰 앱 목록의 번호
    web: bool  # 웹 검색 결과를 받아 올 수 있는지(SearXNG 연결)
    spots: dict[str, Spot]  # 바탕화면 아이콘의 자리
    desk_favorites: bool  # 바탕화면에 즐겨찾기도 놓을지
    categories: list[CategoryOut]
    bookmarks: list[BookmarkOut]


class WebSearch(In):
    engine: Literal["google", "naver"]
    q: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class WebResult(BaseModel):
    title: str
    url: str
    text: str


class WebSearchAddress(In):
    url: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)]


class WebEngine(BaseModel):
    engine: str
    count: int
    error: str


class WebSearchSettings(BaseModel):
    url: str
    engines: list[WebEngine] = []  # 저장할 때 시험한 결과


class Lookup(BaseModel):
    id: int
    category_id: int
    category: str
    title: str
    url: str
    # http와 https, www. 유무만 다르다
    similar: bool


class DuplicateItem(BaseModel):
    id: int
    created_at: UtcTime


class DuplicateGroup(BaseModel):
    key: str
    kind: Literal["same", "similar", "title"]
    space: Space
    # 먼저 등록한 것부터
    items: list[DuplicateItem]


class Duplicates(BaseModel):
    groups: list[DuplicateGroup]
    # '모두 유지'를 골라 감춘 묶음의 수
    kept: dict[Space, int]


class ShowKept(In):
    space: Space


class TrashItem(BaseModel):
    id: int
    kind: Literal["bookmark", "category"]
    username: str
    # 히든 카테고리에서 지운 것이면 이름과 주소가 비어 있다
    hidden: bool
    name: str
    url: str
    category: str
    count: int
    deleted_at: UtcTime


class TrashList(BaseModel):
    days: int
    total: int
    items: list[TrashItem]


class Merge(In):
    keep: int
    remove: Annotated[list[int], Field(min_length=1, max_length=1000)]


class KeepAll(In):
    key: str
    space: Space
    ids: list[int]


class About(BaseModel):
    version: str
    # 이 서버가 가진 브라우저 확장의 버전
    extension: str
    license: str


class PackageLicense(BaseModel):
    name: str
    version: str
    license: str
    text: str


class CategoryCount(BaseModel):
    id: int
    name: str
    color: str
    space: Space
    count: int
    broken: int


class MonthCount(BaseModel):
    month: str
    count: int


class SiteCount(BaseModel):
    site: str
    count: int


class ServerStats(BaseModel):
    users: int
    bookmarks: int
    # DB 파일의 크기(바이트)
    size: int


class Stats(BaseModel):
    bookmarks: int
    favorites: int
    broken: int
    # 한 번이라도 연 북마크. 방문 기록을 껐으면 null
    opened: int | None
    categories: list[CategoryCount]
    states: dict[str, int]
    months: list[MonthCount]
    sites: list[SiteCount]
    frequent: list[BookmarkOut]
    # 관리자에게만 보인다
    server: ServerStats | None
