"""브라우저 확장 프로그램 내려받기와 연결."""

import base64
import io
import json
import secrets
import zipfile
from datetime import timedelta
from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy import delete, select

from .. import config, i18n, schemas
from ..auth import DB, CurrentUser, WebOrExtensionUser, client_ip, digest, pairing_limit
from ..db import utcnow
from ..models import ApiToken, PairingCode, User
from ..urls import InvalidUrl, clean

router = APIRouter()
ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"  # 헷갈리는 0·O, 1·I·L은 뺀다
CODE_MINUTES = 10


def _version() -> str:
    manifest = config.EXTENSION_DIR / "manifest.json"
    return json.loads(manifest.read_text("utf-8"))["version"] if manifest.is_file() else ""


def _files() -> dict[str, bytes]:
    if not (config.EXTENSION_DIR / "manifest.json").is_file():
        raise HTTPException(404, "이 서버에는 확장 프로그램 파일이 없습니다.")
    found = {p.relative_to(config.EXTENSION_DIR).as_posix(): p for p in sorted(config.EXTENSION_DIR.rglob("*"))
             if p.is_file() and not p.name.startswith(".")}
    return {name: path.read_bytes() for name, path in found.items() if name != "config.json"}


@router.get("/extension/files")
def files(_: WebOrExtensionUser):
    """설치된 확장이 스스로 업데이트할 때 받는 파일. 서버 주소(config.json)는 그대로 두므로 넣지 않는다."""
    return {"version": _version(), "files": {name: base64.b64encode(body).decode() for name, body in _files().items()}}


@router.post("/extension/download")
def download(body: schemas.DownloadRequest, _: CurrentUser):
    """화면이 접속 중인 주소를 설정 파일로 넣어 zip을 만든다.

    남이 만든 링크로 다른 서버 주소가 든 파일을 받게 되는 일이 없도록 GET이 아닌 POST로 둔다.
    """
    try:
        parts = urlsplit(clean(body.server))
    except InvalidUrl as exc:
        raise HTTPException(422, str(exc)) from exc
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in _files().items():
            archive.writestr(name, content)
        archive.writestr("config.json", json.dumps({"server": f"{parts.scheme}://{parts.netloc}"}))
    return Response(out.getvalue(), media_type="application/zip",
                    headers={"Content-Disposition": 'attachment; filename="onelink-extension.zip"'})


@router.post("/extension/pairing-code", status_code=201)
def pairing_code(user: CurrentUser, db: DB):
    code = "".join(secrets.choice(ALPHABET) for _ in range(8))
    # 새 코드를 만들면 이전 코드는 못 쓴다.
    db.execute(delete(PairingCode).where((PairingCode.user_id == user.id) | (PairingCode.expires_at < utcnow())))
    db.add(PairingCode(code_hash=digest(code), user_id=user.id, expires_at=utcnow() + timedelta(minutes=CODE_MINUTES)))
    db.commit()
    return {"code": f"{code[:4]}-{code[4:]}", "minutes": CODE_MINUTES}


@router.post("/extension/pair", status_code=201)
def pair(body: schemas.PairRequest, request: Request, db: DB):
    pairing_limit.hit(client_ip(request))
    code = "".join(c for c in body.code.upper() if c.isalnum())
    # 지우기에 성공한 요청만 이어 가므로 같은 코드를 동시에 보내도 한 번만 쓰인다.
    user_id = db.scalar(
        delete(PairingCode).where(PairingCode.code_hash == digest(code), PairingCode.expires_at > utcnow())
        .returning(PairingCode.user_id)
    )
    user = db.get(User, user_id) if user_id else None
    if not user or not user.is_active:
        raise HTTPException(400, "연결 코드가 맞지 않거나 시간이 지났습니다. 새 코드를 만들어 주세요.")
    token = secrets.token_urlsafe(32)
    db.add(ApiToken(user_id=user.id, name=body.name or i18n.t("브라우저 확장"), token_hash=digest(token), last_used_at=utcnow()))
    db.commit()
    return {"token": token, "username": user.username}


@router.get("/extension/session", response_model=schemas.ExtensionSession)
def session(user: WebOrExtensionUser):
    return {"username": user.username, "theme": user.theme, "work_enabled": user.work_enabled,
            "latest_version": _version()}


@router.get("/tokens", response_model=list[schemas.TokenOut])
def tokens(user: CurrentUser, db: DB):
    return db.scalars(select(ApiToken).where(ApiToken.user_id == user.id).order_by(ApiToken.id)).all()


@router.delete("/tokens/{token_id}", status_code=204)
def revoke(token_id: int, user: CurrentUser, db: DB):
    done = db.execute(delete(ApiToken).where(ApiToken.id == token_id, ApiToken.user_id == user.id))
    if not done.rowcount:
        raise HTTPException(404, "연결을 찾을 수 없습니다.")
    db.commit()
