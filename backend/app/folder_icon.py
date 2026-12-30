"""폴더에 쓰는 그림. 올리거나 링크로 준 것을 작은 PNG로 다시 그려 DB에 둔다."""

import hashlib
import io
import warnings
from datetime import timedelta

from PIL import Image, ImageOps
from sqlalchemy import delete, select

from .db import utcnow
from .favicons import BAD_IMAGE, FORMATS
from .models import Category, IconImage, Trash
from .wallpaper import MAX_PIXELS, one_at_a_time

SIZE = 192
LINK_LIMIT = 10 * 1024 * 1024
PREFIX = "img:"
# 고른 뒤 저장하지 않은 그림을 남겨 두는 시간
UNUSED = timedelta(days=1)


def to_png(body: bytes) -> bytes:
    """읽을 수 없는 파일이면 ValueError."""
    try:
        with one_at_a_time, warnings.catch_warnings():
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(body), formats=FORMATS) as image:
                if image.width * image.height > MAX_PIXELS:
                    raise ValueError("too many pixels")
                image.draft("RGB", (SIZE * 2, SIZE * 2))
                icon = ImageOps.exif_transpose(image).convert("RGBA")
            # 둘레의 투명한 곳을 잘라 폴더와 비슷한 크기로 보이게 한다.
            icon = icon.crop(icon.getchannel("A").getbbox() or (0, 0, *icon.size))
            icon.thumbnail((SIZE, SIZE), Image.Resampling.LANCZOS)
            clean = Image.new("RGBA", icon.size)
            clean.paste(icon)
            out = io.BytesIO()
            clean.save(out, "PNG", optimize=True)
            return out.getvalue()
    except BAD_IMAGE as error:
        raise ValueError(str(error)) from error


def save(db, user_id: int, png: bytes) -> str:
    """저장하고 Category.icon에 넣을 값을 돌려준다. 커밋은 부른 쪽에서 한다."""
    sweep(db, user_id)
    digest = hashlib.sha256(png).hexdigest()
    row = db.get(IconImage, (user_id, digest))
    if row:
        row.created_at = utcnow()
    else:
        db.add(IconImage(user_id=user_id, digest=digest, png=png))
    return PREFIX + digest


def exists(db, user_id: int, icon: str) -> bool:
    return not icon.startswith(PREFIX) or bool(db.scalar(
        select(IconImage.digest).where(IconImage.user_id == user_id, IconImage.digest == icon.removeprefix(PREFIX))))


def sweep(db, user_id: int) -> None:
    """쓰지 않는 그림을 지운다. 휴지통에 있는 카테고리의 것은 되돌릴 수 있게 남긴다."""
    old = db.scalars(select(IconImage.digest).where(IconImage.user_id == user_id, IconImage.created_at < utcnow() - UNUSED))
    for digest in old.all():
        used = db.scalar(select(Category.id).where(Category.user_id == user_id, Category.icon == PREFIX + digest).limit(1)) \
            or db.scalar(select(Trash.id).where(Trash.user_id == user_id, Trash.data.contains(PREFIX + digest)).limit(1))
        if not used:
            db.execute(delete(IconImage).where(IconImage.user_id == user_id, IconImage.digest == digest))
