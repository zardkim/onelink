<img src="assets/brand/logo-light.svg" alt="OneLink" height="48">

NAS나 리눅스 서버에 도커로 설치해 쓰는 북마크 페이지입니다.

- 카테고리별 북마크, 즐겨찾기, 검색, 끌어서 순서 바꾸기
- 사이트 제목과 파비콘 자동 가져오기
- 사용자마다 분리된 북마크, 켜고 끌 수 있는 업무 공간
- 등록할 때 중복 알림, 중복된 북마크 합치기
- 사이트에 접속되는지 자동 확인
- 새 북마크 자동 분류(내 북마크와 내장 규칙, 원하면 Claude AI)
- 보고 있는 페이지를 바로 등록하는 브라우저 확장(Chrome·Edge)과 북마크 버튼
- 브라우저 북마크 HTML 가져오기와 내보내기
- 라이트·다크 테마, 모바일 화면
- 휴대폰과 PC에 앱으로 설치(PWA), 서버에 연결되지 않아도 마지막 목록 보기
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
| `ANTHROPIC_API_KEY` | 없음 | AI 분류용 Claude API 키(선택) |
| `TZ` | `Asia/Seoul` | 시간대 |

HTTPS는 리버스 프록시로 연결합니다. 프록시가 `X-Forwarded-Proto` 헤더를 보내면 로그인 쿠키가 HTTPS 전용이 됩니다.

모든 데이터는 `./data`에 있습니다. 업데이트로 데이터 구조가 바뀔 때는 `./data/backups`에 사본을 먼저 만듭니다.

## 앱으로 설치

브라우저는 HTTPS 주소이거나 서버를 설치한 장비의 `localhost`일 때만 앱 설치를 허용합니다.

| 접속 주소 | 북마크 화면 | 브라우저 확장 | 앱 설치·오프라인 |
|---|---|---|---|
| `http://localhost:12700` (설치한 장비에서) | 가능 | 가능 | 가능 |
| `http://NAS-IP:12700` (다른 기기에서) | 가능 | 가능 | 불가 |
| `https://내 도메인` | 가능 | 가능 | 가능 |

- 안드로이드: 설정 → 앱으로 설치. 설치하면 다른 앱의 공유 메뉴에 OneLink가 나타나 바로 북마크를 추가할 수 있습니다.
- 아이폰: Safari의 공유 버튼 → 홈 화면에 추가. 아이폰은 웹앱이 공유를 받을 수 없으므로 주소를 붙여 넣어 추가합니다.
- 서버에 연결되지 않으면 마지막으로 받은 목록을 읽기 전용으로 보여 줍니다. 로그아웃하면 기기에 저장된 목록을 지웁니다.

## 브라우저 확장

1. 설정 → 브라우저 확장에서 파일을 내려받아 압축을 풉니다.
2. `chrome://extensions`(Edge는 `edge://extensions`)에서 개발자 모드를 켜고 압축을 푼 폴더를 불러옵니다.
3. 설정에서 만든 연결 코드를 확장에 입력합니다.

확장은 아이콘을 눌렀을 때 보고 있던 탭의 주소, 제목, 아이콘만 읽고, 입력한 OneLink 서버에만 접속합니다.

## 자동 분류와 AI

북마크를 추가하면 같은 사이트를 담아 둔 카테고리나 사이트 종류를 보고 카테고리를 고릅니다. 여기까지는 외부로 아무것도 보내지 않습니다.

그래도 정하지 못한 사이트는 Claude에게 물을 수 있습니다. 기본은 꺼짐이며, 관리자가 설정 → AI 분류에서 [Claude Console](https://platform.claude.com)의 API 키를 넣고 켭니다. 사용한 만큼 그 계정에 요금이 청구됩니다.

- 보내는 것: 사이트의 주소(물음표 뒷부분 제외), 제목, 설명, 추가하는 사람의 카테고리 이름. 내부망 주소는 보내지 않습니다.
- 화면에서 넣은 키는 `./data`의 DB와 백업에 저장됩니다. 저장하고 싶지 않으면 `.env` 파일에 `ANTHROPIC_API_KEY`로 넣으세요. 환경 변수가 우선합니다.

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
