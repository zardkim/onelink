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
- 매일 자동 백업과 되돌리기
- 라이트·다크 테마, 모바일 화면
- 휴대폰과 PC에 앱으로 설치(PWA), 서버에 연결되지 않아도 마지막 목록 보기
- 한국어, 영어 화면
- amd64, arm64 지원

## 설치

**필요한 것:** 도커와 Docker Compose가 있는 리눅스 서버나 NAS(64비트 Intel·AMD 또는 ARM). 32비트 ARM은 지원하지 않습니다.

### 1. 설치 파일 받기

폴더를 만들고 `docker-compose.yml`을 받습니다.

```bash
mkdir onelink && cd onelink
curl -fO https://gitea.nurilab.pe.kr/nuricom/onelink/raw/branch/main/docker-compose.yml
```

### 2. 설정하기

그대로 실행해도 됩니다. 바꿀 값이 있으면 같은 폴더에 `.env` 파일을 만들어 적습니다.

```bash
PORT=12700
PUID=1000
PGID=1000
```

| 변수 | 기본값 | 설명 |
|---|---|---|
| `PORT` | `12700` | 접속 포트 |
| `PUID`, `PGID` | `1000` | `./data` 폴더를 소유할 사용자와 그룹 번호. NAS에서는 터미널의 `id 사용자이름`으로 확인합니다 |
| `ANTHROPIC_API_KEY` | 없음 | AI 분류용 Claude API 키(선택) |
| `TZ` | `Asia/Seoul` | 시간대 |

### 3. 실행하기

```bash
docker compose up -d
```

로그인 없이 이미지를 받을 수 있고, 장비에 맞는 이미지가 자동으로 선택됩니다.

### 4. 첫 계정 만들기

`http://서버주소:12700`에 접속해 계정을 만들면 그 계정이 관리자가 됩니다.
**인터넷에 공개하기 전에 첫 계정부터 만드세요.** 먼저 접속한 사람이 관리자가 됩니다.

다른 사람이 쓰게 하려면 설정 → 사용자에서 추가하거나 회원가입을 허용합니다. 언어는 설정 → 언어에서 바꿉니다.

### NAS의 화면에서 설치하기

Synology Container Manager, Portainer처럼 Compose를 지원하는 관리 화면에서는 새 프로젝트를 만들고 [`docker-compose.yml`](docker-compose.yml)의 내용을 붙여 넣습니다. 데이터는 그 프로젝트 폴더의 `data`에 저장됩니다. 폴더는 NAS 자체 디스크에 두세요. 네트워크 공유(NFS·SMB) 폴더에서는 DB가 손상될 수 있습니다.

### HTTPS 연결

리버스 프록시에서 도메인을 `http://서버주소:12700`으로 연결합니다. OneLink 쪽에서 바꿀 설정은 없습니다. 프록시가 아래 헤더를 보내면 로그인 쿠키가 HTTPS 전용이 됩니다.

```nginx
location / {
    proxy_pass http://127.0.0.1:12700;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
    client_max_body_size 20m;
}
```

## 업데이트

```bash
docker compose pull && docker compose up -d
```

데이터 구조가 바뀌는 업데이트는 시작할 때 자동으로 백업한 뒤 적용합니다. 특정 버전에 고정하려면 `docker-compose.yml`의 `latest`를 `0.6.0` 같은 버전으로 바꿉니다.

## 백업과 복원

모든 데이터는 `./data`에 있습니다. 매일 한 번 `./data/backups`에 DB 사본을 만들고 최근 7개를 남깁니다. 같은 디스크에 있으므로, 설정 → 백업에서 가끔 내려받거나 `data/backups`를 다른 장비로 복사해 두세요. 백업 파일에는 비밀번호 해시와 화면에서 저장한 API 키가 들어 있습니다.

실행 중인 `onelink.db`를 직접 복사하지 마세요. 최근에 저장한 내용이 빠질 수 있습니다.

되돌리려면 서버를 멈추고 아래 명령을 실행합니다.

```bash
docker compose down
docker compose run --rm onelink python -m app.backups            # 백업 목록
docker compose run --rm onelink python -m app.backups 파일이름   # 그 백업으로 되돌리기 (latest는 가장 최근 것)
docker compose up -d
```

되돌리기 직전의 데이터는 `before-restore`가 붙은 백업으로 남습니다. 되돌린 뒤에는 모두 다시 로그인해야 합니다.

**새 서버로 옮기기:** 새 서버에서 1~2번을 하고, 백업 파일을 `data/backups`에 넣은 뒤 위의 되돌리기 명령을 실행합니다. 사이트 아이콘은 자동으로 다시 받아 옵니다.

## 문제 해결

| 증상 | 확인할 것 |
|---|---|
| 접속되지 않음 | `docker compose ps`와 `docker compose logs onelink`를 봅니다. 포트가 겹치면 `.env`의 `PORT`를 바꿉니다 |
| 로그에 권한 오류 | `PUID`, `PGID`가 `data` 폴더를 쓸 수 있는 사용자인지 확인합니다 |
| 앱으로 설치되지 않음 | HTTPS 주소로 접속했는지 확인합니다 |
| 공유기·NAS 주소의 상태가 나오지 않음 | 관리자가 설정 → 내부망 접속을 켭니다 |
| 확장이 연결되지 않음 | 서버 주소를 확인하고 연결 코드를 새로 만듭니다. 코드는 10분 동안 한 번만 쓸 수 있습니다 |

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

문구는 코드에 한국어로 쓰고 번역을 따로 둡니다. 번역이 빠지면 시험이 실패합니다. 언어를 추가하려면 아래 세 곳에 넣습니다.

- 화면: `frontend/src/i18n/`에 `en.ts`와 같은 형식의 파일
- 서버: `backend/app/i18n.py`의 `NAMES`와 `MESSAGES`
- 확장: `extension/_locales/`에 폴더 하나

테마를 추가하려면 `frontend/src/themes/`에 `light.ts`와 같은 형식의 파일을 하나 넣습니다.
데이터 구조를 바꾸면 `backend`에서 `.venv/bin/alembic revision --autogenerate -m "설명"`으로 변경 파일을 만듭니다.
