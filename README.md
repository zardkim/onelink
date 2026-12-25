<img src="assets/brand/logo-light.svg" alt="OneLink" height="48">

NAS나 리눅스 서버에 도커로 설치해 쓰는 북마크 페이지입니다.

- 카테고리별 북마크, 즐겨찾기, 검색, 끌어서 순서 바꾸기
- 사이트 제목과 파비콘 자동 가져오기
- 사용자마다 분리된 북마크, 켜고 끌 수 있는 업무 공간
- 보고 있는 페이지를 바로 등록하는 브라우저 확장(Chrome·Edge)과 북마크 버튼
- 브라우저 북마크 HTML 가져오기와 내보내기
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

## 브라우저 확장

1. 설정 → 브라우저 확장에서 파일을 내려받아 압축을 풉니다.
2. `chrome://extensions`(Edge는 `edge://extensions`)에서 개발자 모드를 켜고 압축을 푼 폴더를 불러옵니다.
3. 설정에서 만든 연결 코드를 확장에 입력합니다.

확장은 아이콘을 눌렀을 때 보고 있던 탭의 주소, 제목, 아이콘만 읽고, 입력한 OneLink 서버에만 접속합니다.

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

`extension/`은 빌드 없이 그대로 불러와 시험할 수 있습니다. 확장을 고치면 `extension/manifest.json`의 `version`을 올립니다. 그래야 설치한 사용자에게 새 버전 안내가 나옵니다.

테마를 추가하려면 `frontend/src/themes/`에 `light.ts`와 같은 형식의 파일을 하나 넣습니다.
데이터 구조를 바꾸면 `backend`에서 `.venv/bin/alembic revision --autogenerate -m "설명"`으로 변경 파일을 만듭니다.
