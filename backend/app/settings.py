from sqlalchemy.orm import Session

from .models import Setting

# 값의 종류는 기본값을 따른다. 비밀 값은 여기 넣지 않는다(관리자 화면에 그대로 나간다).
DEFAULTS: dict[str, bool | int] = {"signup_enabled": False, "allow_lan": False, "check_hours": 6, "apps_update": True,
                                      # 자동 백업: 0 끄기, 1 매일, 7 매주, 30 매달. day는 요일(월요일 0) 또는 날짜, minute는 자정부터의 분
                                      "backup_every": 1, "backup_day": 0, "backup_minute": 240}


def get_text(db: Session, key: str) -> str | None:
    row = db.get(Setting, key)
    return row.value if row else None


def site_name(db: Session) -> str:
    return get_text(db, "site_name") or "OneLink"


def get_int(db: Session, key: str) -> int:
    value = get_text(db, key)
    return int(DEFAULTS[key]) if value is None else int(value)


def get_bool(db: Session, key: str) -> bool:
    return bool(get_int(db, key))


def put(db: Session, key: str, value: bool | int | str) -> None:
    db.merge(Setting(key=key, value=value if isinstance(value, str) else str(int(value))))
