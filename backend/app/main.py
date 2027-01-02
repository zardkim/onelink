import json
import logging
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import text

from . import backups, changes, config, favicons, i18n, status, tagging, vault
from .auth import DB, bearer
from .db import SessionLocal, migrate
from .routers import about, account, admin, apps, board, classify, duplicates, extension, organize, reports, tags, transfer, trash, web_search
from .settings import site_name

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data:; font-src 'self' data:; style-src 'self' 'unsafe-inline'; "
        "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
}
# 아이폰에서 웹으로 열 때 새 탭 안에 띄우는 조각. 이 앱 안에서만 띄울 수 있다.
FRAME = {"Content-Security-Policy": "default-src 'none'; script-src 'self'; base-uri 'none'; frame-ancestors 'self'"}
MANIFESTS = ("manifest.webmanifest", "manifest.en.webmanifest")
LABELS = {"username": "아이디", "password": "비밀번호", "new": "새 비밀번호", "name": "이름",
          "title": "이름", "url": "주소", "color": "색상", "api_key": "API 키", "model": "모델", "site_name": "사이트 이름", "q": "찾는 말", "pin": "비밀번호"}


@asynccontextmanager
async def lifespan(_: FastAPI):
    backups.sweep_leftovers()
    migrate()
    with SessionLocal() as db:
        vault.prepare(db)
    favicons.resume()
    tagging.resume()
    status.start()
    yield
    status.stop()


app = FastAPI(title="OneLink", version=config.VERSION, docs_url=None, redoc_url=None, openapi_url=None,
              lifespan=lifespan)
for module in (about, account, admin, apps, board, classify, duplicates, extension, organize, reports, tags, transfer, trash, web_search):
    app.include_router(module.router, prefix="/api/v1")


app.add_middleware(GZipMiddleware, minimum_size=2048, compresslevel=6)


def _is_cross_site(request: Request) -> bool:
    """다른 사이트가 사용자의 쿠키로 요청을 보내는 것(CSRF)을 막는다."""
    # 확장 프로그램의 요청은 쿠키를 전혀 쓰지 않으므로 해당하지 않는다.
    if bearer(request) is not None or request.url.path == "/api/v1/extension/pair":
        return False
    # HTTPS와 localhost에서는 브라우저가 직접 알려 준다. 프록시가 Host를 바꿔도 정확하다.
    site = request.headers.get("sec-fetch-site")
    if site:
        return site not in ("same-origin", "none")
    origin = request.headers.get("origin")
    if not origin:
        return False
    hosts = {request.headers.get("host"), request.headers.get("x-forwarded-host")}
    return urlsplit(origin).netloc not in hosts


@app.middleware("http")
async def guard(request: Request, call_next):
    i18n.language.set(i18n.pick(request.headers.get("accept-language")))
    if request.method not in ("GET", "HEAD", "OPTIONS") and _is_cross_site(request):
        response = JSONResponse({"detail": i18n.t("다른 사이트에서 보낸 요청은 처리하지 않습니다.")}, 403)
    elif backups.restoring and request.url.path.startswith("/api/"):
        response = JSONResponse({"detail": i18n.t("백업으로 되돌리는 중입니다. 잠시 후 다시 해 주세요.")}, 503)
    elif request.url.path != "/api/v1/admin/restore" and int(request.headers.get("content-length") or 0) > config.MAX_BODY:
        response = JSONResponse({"detail": i18n.t("파일이 너무 큽니다. 20MB까지 올릴 수 있습니다.")}, 413)
    else:
        response = await call_next(request)
        if response.status_code < 400:
            changes.note(request.method, request.url.path, getattr(request.state, "user_id", None))
    for key, value in HEADERS.items():
        response.headers.setdefault(key, value)
    if request.url.path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


@app.exception_handler(RequestValidationError)
async def invalid(_: Request, exc: RequestValidationError):
    """화면에 그대로 보여 줄 수 있는 한 문장으로 바꾼다. 입력값(비밀번호 등)은 돌려주지 않는다."""
    error = exc.errors()[0]
    label = LABELS.get(str(error["loc"][-1]), "입력값")
    limits = error.get("ctx", {})
    match error["type"]:
        case "value_error":
            message = str(limits.get("error", "")) or f"{label}: 입력한 내용을 확인해 주세요."
        case "string_too_short" if limits.get("min_length") == 1:
            message = f"{label}: 내용을 입력해 주세요."
        case "string_too_short":
            message = f"{label}: {limits['min_length']}자 이상 입력해 주세요."
        case "string_too_long":
            message = f"{label}: {limits['max_length']}자까지 쓸 수 있습니다."
        case _:
            message = f"{label}: 입력한 내용을 확인해 주세요."
    return JSONResponse({"detail": i18n.t(message)}, 422)


@app.exception_handler(HTTPException)
async def refused(_: Request, exc: HTTPException):
    return JSONResponse({"detail": i18n.t(exc.detail)}, exc.status_code, exc.headers)


@app.get("/healthz")
def healthz(db: DB):
    db.execute(text("select 1 from users limit 1"))
    return {"status": "ok", "version": config.VERSION}


@app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
def unknown_api(path: str):
    raise HTTPException(404, "없는 기능입니다.")


@app.get("/{path:path}", include_in_schema=False)
def web(path: str):
    """빌드된 화면 파일을 내보내고, 나머지 주소는 화면이 직접 처리하도록 index.html을 준다."""
    if path in MANIFESTS and (config.STATIC_DIR / path).is_file():
        with SessionLocal() as db:
            name = site_name(db)
        data = json.loads((config.STATIC_DIR / path).read_text("utf-8")) | {"name": name, "short_name": name}
        return JSONResponse(data, media_type="application/manifest+json", headers={"Cache-Control": "no-cache"})
    file = (config.STATIC_DIR / path).resolve()
    if path and file.is_relative_to(config.STATIC_DIR) and file.is_file():
        cache = "public, max-age=31536000, immutable" if path.startswith("assets/") else "no-cache"
        return FileResponse(file, headers={"Cache-Control": cache, **(FRAME if path == "web.html" else {})})
    index = config.STATIC_DIR / "index.html"
    if path.startswith("assets/") or not index.is_file():
        raise HTTPException(404, "파일이 없습니다.")
    return FileResponse(index, headers={"Cache-Control": "no-cache"})
