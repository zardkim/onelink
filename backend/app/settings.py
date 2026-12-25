from sqlalchemy.orm import Session

from .models import Setting

DEFAULTS = {"signup_enabled": False, "allow_lan": False}


def get_bool(db: Session, key: str) -> bool:
    row = db.get(Setting, key)
    return row.value == "1" if row else DEFAULTS[key]


def set_bool(db: Session, key: str, value: bool) -> None:
    db.merge(Setting(key=key, value="1" if value else "0"))
