"""다른 서비스의 API 키를 암호화해 DB에 둔다.

암호를 푸는 열쇠는 DB가 아니라 /data/secret.key에 있다. 백업 파일에는 넣지 않으므로 그것만으로는 키를 알아낼 수 없다.
"""

import logging
import os
from functools import lru_cache

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import select

from . import config
from .models import Setting

log = logging.getLogger("onelink.vault")
MARK = "enc:"


@lru_cache(1)
def _box() -> Fernet:
    path = config.DATA_DIR / "secret.key"
    try:
        return Fernet(path.read_bytes().strip())
    except FileNotFoundError:
        pass
    except ValueError:
        path.replace(path.with_name("secret.key.damaged"))
        log.warning("secret.key가 손상되어 새로 만듭니다. AI의 API 키를 다시 입력해야 합니다.")
    key, part = Fernet.generate_key(), path.with_name("secret.key.part")
    part.unlink(missing_ok=True)
    with open(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as file:
        file.write(key)
        file.flush()
        os.fsync(file.fileno())
    part.replace(path)
    return Fernet(key)


def seal(text: str) -> str:
    return MARK + _box().encrypt(text.encode()).decode() if text else ""


def unseal(saved: str | None) -> str:
    """풀 수 없으면 빈 문자열. 다른 서버의 백업으로 되돌렸거나 열쇠 파일이 없어진 경우다."""
    if not saved or not saved.startswith(MARK):
        return ""
    try:
        return _box().decrypt(saved.removeprefix(MARK).encode()).decode()
    except InvalidToken:
        return ""


def prepare(db) -> None:
    """열쇠를 준비하고, 암호화하지 않던 0.6.0에서 저장한 키를 암호화한다."""
    _box()
    for row in db.scalars(select(Setting).where(Setting.key == "ai_key", Setting.value != "")):
        if not row.value.startswith(MARK):
            row.value = seal(row.value)
    db.commit()
