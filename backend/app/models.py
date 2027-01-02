from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, LargeBinary, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base, utcnow


def _owner() -> ForeignKey:
    return ForeignKey("users.id", ondelete="CASCADE")


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role in ('admin','user')", name="ck_users_role"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(32))
    # 대소문자만 다른 아이디가 생기지 않도록 비교용 값을 따로 둔다.
    username_key: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(8), default="user")
    is_active: Mapped[bool] = mapped_column(default=True)
    theme: Mapped[str] = mapped_column(String(32), default="system")
    language: Mapped[str] = mapped_column(String(8), default="system", server_default="system")
    work_enabled: Mapped[bool] = mapped_column(default=False)
    auto_category: Mapped[bool] = mapped_column(default=True, server_default="1")
    track_visits: Mapped[bool] = mapped_column(default=True, server_default="1")
    auto_tags: Mapped[bool] = mapped_column(default=True, server_default="1")
    # 바탕화면과 창의 모양. mac 또는 windows
    desktop: Mapped[str] = mapped_column(String(8), default="mac", server_default="mac")
    # 화면이 가진 그림의 이름, 또는 올린 사진을 뜻하는 photo
    wallpaper: Mapped[str] = mapped_column(String(32), default="hills", server_default="hills")
    photo: Mapped[str | None] = mapped_column(String(64))
    # 바탕화면에서 끌어 놓은 아이콘의 자리(JSON)와 즐겨찾기를 함께 놓을지. 어느 PC에서나 같다.
    icon_spots: Mapped[str] = mapped_column(Text, default="{}", server_default="{}")
    desk_favorites: Mapped[bool] = mapped_column(default=True, server_default="1")
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    # 이번 요청에서 열어 볼 수 있는 히든 카테고리. 저장하지 않으며 auth.py가 채운다.
    opened = frozenset()


class Layout(Base):
    """기기마다 다른 화면 배치(창의 자리와 보기 방식). 브라우저에도 있지만 백업에 들어가도록 여기에도 둔다."""

    __tablename__ = "layouts"

    user_id: Mapped[int] = mapped_column(_owner(), primary_key=True)
    device: Mapped[str] = mapped_column(String(32), primary_key=True)
    kind: Mapped[str] = mapped_column(String(8))  # desk, phone
    data: Mapped[str] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(default=utcnow)


class AppReport(Base):
    """휴대폰에서 열리지 않는다고 알려 온 앱 주소. 북마크의 주소나 이름은 담지 않는다."""

    __tablename__ = "app_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    address: Mapped[str] = mapped_column(String(200), unique=True)
    name: Mapped[str] = mapped_column(String(60))
    device: Mapped[str] = mapped_column(String(80))
    count: Mapped[int] = mapped_column(default=1)
    last_at: Mapped[datetime] = mapped_column(default=utcnow)


class LoginSession(Base):
    __tablename__ = "sessions"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(_owner(), index=True)
    expires_at: Mapped[datetime] = mapped_column(index=True)


class PairingCode(Base):
    __tablename__ = "pairing_codes"

    code_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(_owner(), index=True)
    expires_at: Mapped[datetime]


class ApiToken(Base):
    """확장 프로그램용 토큰. 북마크 등록에 필요한 기능만 쓸 수 있다."""

    __tablename__ = "api_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(_owner(), index=True)
    name: Mapped[str] = mapped_column(String(80))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    last_used_at: Mapped[datetime | None]


class Category(Base):
    __tablename__ = "categories"
    __table_args__ = (
        CheckConstraint("space in ('personal','work')", name="ck_categories_space"),
        Index("ix_categories_owner", "user_id", "space", "position"),
        Index("ux_categories_hidden", "user_id", unique=True, sqlite_where=text("hidden")),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(_owner())
    space: Mapped[str] = mapped_column(String(8), default="personal")
    name: Mapped[str] = mapped_column(String(60))
    color: Mapped[str] = mapped_column(String(7))
    # 비어 있으면 보통 폴더, 이름이면 화면이 가진 그림, img:해시면 IconImage
    icon: Mapped[str] = mapped_column(String(80), default="", server_default="")
    position: Mapped[int] = mapped_column(default=0)
    # manual이면 position 순서. 나머지는 화면이 정렬한다.
    sort: Mapped[str] = mapped_column(String(8), default="manual", server_default="manual")
    descending: Mapped[bool] = mapped_column(default=False, server_default="0")
    # 계정마다 하나씩 처음부터 주어지는 히든 카테고리
    hidden: Mapped[bool] = mapped_column(default=False, server_default="0")
    # 히든 카테고리의 숫자 6자리 해시. 아직 정하지 않았으면 없다.
    pin_hash: Mapped[str | None] = mapped_column(Text)

    @property
    def has_pin(self) -> bool:
        return self.pin_hash is not None


class IconImage(Base):
    """사용자가 폴더에 쓰려고 올린 그림. 다시 받아 올 곳이 없으므로 백업에 들어가도록 DB에 둔다."""

    __tablename__ = "icon_images"

    user_id: Mapped[int] = mapped_column(_owner(), primary_key=True)
    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    png: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class Favicon(Base):
    __tablename__ = "favicons"

    id: Mapped[int] = mapped_column(primary_key=True)
    content_hash: Mapped[str] = mapped_column(String(64), unique=True)
    fetched_at: Mapped[datetime] = mapped_column(default=utcnow)


class Bookmark(Base):
    __tablename__ = "bookmarks"
    __table_args__ = (
        # 같은 주소를 일부러 두 번 넣을 수 있으므로 고유 제약은 걸지 않는다.
        Index("ix_bookmarks_url", "user_id", "normalized_url"),
        Index("ix_bookmarks_category", "category_id", "position"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(_owner())
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(300))
    # 제목을 입력하지 않은 경우에만 사이트에서 가져온 제목으로 바꾼다.
    title_auto: Mapped[bool] = mapped_column(default=False)
    url: Mapped[str] = mapped_column(Text)
    normalized_url: Mapped[str] = mapped_column(Text)
    favicon_id: Mapped[int | None] = mapped_column(ForeignKey("favicons.id", ondelete="SET NULL"))
    # 확장이 알려 준 아이콘 주소. 서버가 페이지를 읽지 못할 때 쓴다.
    icon_hint: Mapped[str | None] = mapped_column(Text)
    site_checked_at: Mapped[datetime | None]
    check_enabled: Mapped[bool] = mapped_column(default=True, server_default="1")
    # 서버의 접속은 막지만 직접 열어 보니 정상이라고 사용자가 알려 준 사이트
    limited_ok: Mapped[bool] = mapped_column(default=False, server_default="0")
    # 휴대폰 앱을 여는 주소(youtube:// 등)와, 묻지 않고 바로 앱으로 여는지
    app_url: Mapped[str] = mapped_column(Text, default="", server_default="")
    # 휴대폰에서 누르면: ask 고르기, app 앱, web 웹
    open_in: Mapped[str] = mapped_column(String(8), default="ask", server_default="ask")
    # 쉼표로 이은 태그. 태그에는 쉼표가 없다.
    tags: Mapped[str] = mapped_column(Text, default="", server_default="")
    # 새로 등록해 뒤에서 태그를 지어 붙이는 중
    tags_wanted: Mapped[bool] = mapped_column(default=False, server_default="0")
    is_favorite: Mapped[bool] = mapped_column(default=False)
    position: Mapped[int] = mapped_column(default=0)
    # 마지막 방문 시각과, 그때의 방문 점수. 하나하나의 방문 이력은 남기지 않는다.
    last_visited_at: Mapped[datetime | None]
    visit_score: Mapped[float] = mapped_column(default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(default=utcnow)


class DuplicateIgnore(Base):
    """'모두 유지'를 고른 묶음. 그때 없던 북마크가 더해지면 다시 보여 준다."""

    __tablename__ = "duplicate_ignores"

    user_id: Mapped[int] = mapped_column(_owner(), primary_key=True)
    space: Mapped[str] = mapped_column(String(8), primary_key=True)
    group_key: Mapped[str] = mapped_column(Text, primary_key=True)
    members: Mapped[str] = mapped_column(Text)


class Trash(Base):
    """지운 북마크 하나, 또는 카테고리 하나와 그 안의 북마크. data에 되돌릴 내용이 들어 있다."""

    __tablename__ = "trash"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(_owner(), index=True)
    kind: Mapped[str] = mapped_column(String(8))  # bookmark, category
    name: Mapped[str] = mapped_column(String(300))
    hidden: Mapped[bool]
    data: Mapped[str] = mapped_column(Text)
    deleted_at: Mapped[datetime] = mapped_column(default=utcnow, index=True)


class SiteCheck(Base):
    """주소별 마지막 검사 결과. 여러 사용자가 같은 주소를 등록해도 한 번만 검사한다."""

    __tablename__ = "site_checks"

    url: Mapped[str] = mapped_column(Text, primary_key=True)
    state: Mapped[str] = mapped_column(String(10), default="unknown")  # ok, limited, gone, down, unknown
    reason: Mapped[str] = mapped_column(String(200), default="")
    fail_count: Mapped[int] = mapped_column(default=0)
    # 사용자가 검사를 요청했지만 아직 하지 않았다
    requested: Mapped[bool] = mapped_column(default=False)
    checked_at: Mapped[datetime | None]
    changed_at: Mapped[datetime | None]


class Setting(Base):
    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text)
