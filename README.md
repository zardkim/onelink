<img src="assets/brand/logo-light.svg" alt="OneLink" height="48">

NAS나 리눅스 서버에 도커로 설치해 쓰는 북마크 페이지입니다.

- 카테고리별 북마크, 즐겨찾기, 검색, 끌어서 순서 바꾸기
- 사이트 제목과 파비콘 자동 가져오기
- 사용자마다 분리된 북마크, 켜고 끌 수 있는 업무 공간
- 라이트·다크 테마, 모바일 화면
- amd64, arm64 지원

## 설치

`docker-compose.yml`을 받아 같은 폴더에서 실행합니다.

```bash
docker compose up -d
```

`http://localhost:12700`에 접속해 첫 계정을 만들면 그 계정이 관리자가 됩니다.
**인터넷에 공개하기 전에 첫 계정부터 만드세요.** 먼저 접속한 사람이 관리자가 됩니다.

| 변수 | 기본값 | 설명 |
|---|---|---|
| `PORT` | `12700` | 접속 포트 |
| `PUID`, `PGID` | `1000` | `./data` 폴더를 소유할 사용자와 그룹 번호 |
| `TZ` | `Asia/Seoul` | 시간대 |

HTTPS는 리버스 프록시로 연결합니다. 프록시가 `X-Forwarded-Proto` 헤더를 보내면 로그인 쿠키가 HTTPS 전용이 됩니다.

모든 데이터는 `./data`에 있습니다. 업데이트로 데이터 구조가 바뀔 때는 `./data/backups`에 사본을 먼저 만듭니다.

## 개발

```bash
# 서버 (http://localhost:8000)
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/uvicorn app.main:app --reload
.venv/bin/pytest

# 화면 (http://localhost:5173)
cd frontend
npm install
npm run dev
npm run check && npm test
```

테마를 추가하려면 `frontend/src/themes/`에 `light.ts`와 같은 형식의 파일을 하나 넣습니다.
데이터 구조를 바꾸면 `backend`에서 `.venv/bin/alembic revision --autogenerate -m "설명"`으로 변경 파일을 만듭니다.
