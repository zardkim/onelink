"""내 배경 사진. 올린 파일을 그대로 두지 않고 다시 그려 저장해, 촬영 위치 같은 정보와 숨은 내용을 없앤다."""

import hashlib
import io
import threading
import warnings
from pathlib import Path

from PIL import Image, ImageOps

from . import config
from .favicons import BAD_IMAGE

LONGEST = 2560
# 1억 화소 사진까지 받되, 큰 사진 여러 장을 한꺼번에 펼쳐 메모리가 모자라지 않게 한 장씩 처리한다.
MAX_PIXELS = 100_000_000
one_at_a_time = threading.Lock()


def to_jpeg(body: bytes) -> bytes:
    """읽을 수 없는 파일이면 ValueError."""
    try:
        with one_at_a_time, warnings.catch_warnings():
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(body), formats=["JPEG", "PNG", "WEBP"]) as image:
                if image.width * image.height > MAX_PIXELS:
                    raise ValueError("too many pixels")
                image.draft("RGB", (LONGEST, LONGEST))  # JPEG는 처음부터 줄여서 읽어 메모리를 아낀다
                image.thumbnail((LONGEST, LONGEST), Image.Resampling.LANCZOS)
                photo = ImageOps.exif_transpose(image).convert("RGBA")
            flat = Image.new("RGB", photo.size, "#1c2333")  # 투명한 곳
            flat.paste(photo, mask=photo.getchannel("A"))
            out = io.BytesIO()
            flat.save(out, "JPEG", quality=84, optimize=True, progressive=True)
            return out.getvalue()
    except BAD_IMAGE as error:
        raise ValueError(str(error)) from error


def path_of(user_id: int, digest: str) -> Path:
    return config.WALLPAPER_DIR / f"{user_id}-{digest}.jpg"


def save(user_id: int, jpeg: bytes) -> str:
    digest = hashlib.sha256(jpeg).hexdigest()
    config.WALLPAPER_DIR.mkdir(parents=True, exist_ok=True)
    path = path_of(user_id, digest)
    part = path.with_suffix(".part")
    part.write_bytes(jpeg)
    part.replace(path)
    return digest


def clear(user_id: int, keep: str | None = None) -> None:
    """이 사용자의 사진을 keep만 남기고 지운다."""
    for path in config.WALLPAPER_DIR.glob(f"{user_id}-*"):
        if keep is None or path != path_of(user_id, keep):
            path.unlink(missing_ok=True)
