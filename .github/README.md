<!-- github-docs.sh가 루트의 README.md 로 만든 파일입니다. 직접 고치지 마세요. -->
# <img src="../assets/brand/app-icon.svg" alt="" height="32"> OneLink

**한국어** · [English](README.en.md)

NAS나 리눅스 서버에 도커로 설치해 쓰는 북마크 페이지입니다. 자주 가는 사이트를 한 화면에 모아 두고, 어느 기기에서나 같은 목록을 엽니다.

![OneLink 화면](../assets/screenshots/board-ko.png)

## 특징

### 휴대폰 앱과 연결

북마크를 누르면 유튜브, 쿠팡, 은행 앱 같은 **휴대폰 앱이 바로 열립니다.** 200개가 넘는 앱 목록에서 고르기만 하면 되고, 앱과 웹 중 무엇으로 열지 북마크마다 정할 수 있습니다(앱 주소는 아이폰 기준). 북마크를 옆으로 밀어 즐겨찾기에 넣거나 고칠 수 있고, 홈 화면에 앱처럼 설치할 수도 있습니다.

![휴대폰 첫 화면, 앱으로 열기 메뉴, 앱 고르기](../assets/screenshots/phone-ko.webp)

### 미려한 테마

**맥**과 **윈도우 11** 모양에 라이트, 다크, 네온 색을 골라 섞어 씁니다. 배경 그림은 네 가지가 들어 있고, 내 사진도 넣을 수 있습니다. PC와 휴대폰 화면에 함께 적용됩니다.

![맥 라이트, 윈도우 11 라이트, 맥 다크, 윈도우 11 네온 테마](../assets/screenshots/themes-ko.webp)

### 폴더식 즐겨찾기

카테고리가 바탕화면의 **폴더**가 되고, 누르면 창으로 열립니다. 폴더마다 아이콘, 목록, 카드 중에서 보기를 고르고 어울리는 아이콘을 붙입니다. 폴더와 사이트는 끌어서 옮깁니다. 아래쪽 Dock에는 즐겨찾기, 자주 찾는 곳, 최근 방문한 곳이 나옵니다.

![창으로 연 폴더 두 개와 Dock](../assets/screenshots/folders-ko.webp)

### 사이트 점검

북마크한 사이트가 **아직 열리는지 자동으로 확인합니다.** 접속되지 않는 곳과 없어진 페이지를 이유와 함께 모아 보여 주고, 폴더에는 노란 경고를 붙입니다. 버튼 하나로 지금 바로 점검할 수도 있습니다.

![사이트 상태 화면](../assets/screenshots/check-ko.webp)

### 그 밖의 기능

- **클릭 한 번으로 추가:** Chrome·Edge용 확장과 북마크 버튼으로 보고 있는 페이지를 바로 등록합니다. 제목과 아이콘은 자동으로 가져옵니다.
- **자동 분류:** 내 북마크와 내장 규칙으로 카테고리를 고릅니다. 원하면 AI(Claude, ChatGPT, Gemini, 로컬 LLM)도 쓸 수 있고, 이미 있는 북마크도 한꺼번에 분류합니다.
- **검색과 태그:** 이름, 주소, 태그에서 찾습니다. `google`로 구글을, `플렉스`로 Plex를 찾습니다.
- **북마크 정리:** 중복된 북마크를 찾아 줍니다. 실수로 삭제한 것은 관리자가 30일 안에 휴지통에서 되돌립니다.
- **히든 카테고리:** 계정마다 하나씩 있으며, 숫자 6자리를 넣어야 보이고 검색이나 통계에도 나오지 않습니다.
- **여러 사용자:** 사용자마다 북마크가 분리되고, 개인용과 별도로 업무 공간을 켤 수 있습니다.
- **오프라인:** 서버에 연결되지 않아도 마지막 목록을 봅니다.
- **데이터 관리:** 정한 시각에 폴더 배치와 아이콘까지 자동 백업해 화면에서 바로 되돌리고, 브라우저 북마크 HTML 파일을 가져오거나 내보냅니다.
- 한국어·영어 화면

## 설치 방법

**필요한 것:** 도커와 Docker Compose가 있는 리눅스 서버나 NAS(64비트 Intel·AMD 또는 ARM)

**도커 이미지:** [`zardkim/onelink`](https://hub.docker.com/r/zardkim/onelink) (Docker Hub)

1. 폴더를 만들고 설치 파일을 받습니다.

   ```bash
   mkdir onelink && cd onelink
   curl -fO https://raw.githubusercontent.com/zardkim/onelink/main/.github/docker-compose.yml
   curl -f -o .env https://raw.githubusercontent.com/zardkim/onelink/main/env.example
   ```

2. 포트나 폴더 소유자를 바꾸려면 `.env`를 고칩니다. 그대로 두어도 됩니다.

   | 변수 | 기본값 | 설명 |
   |---|---|---|
   | `PORT` | `12700` | 접속 포트 |
   | `PUID`, `PGID` | `1000` | `./data` 폴더를 소유할 사용자와 그룹 번호. **NAS에서는 `id 사용자이름`으로 확인해 꼭 맞춰 주세요** |
   | `TZ` | `Asia/Seoul` | 시간대 |

3. 실행합니다.

   ```bash
   docker compose up -d
   ```

4. `http://서버주소:12700`에 접속해 계정을 만듭니다. 처음 만든 계정이 관리자가 되므로 **인터넷에 공개하기 전에 첫 계정부터 만드세요.**

데이터는 모두 `./data` 폴더에 저장됩니다. 이 폴더는 서버 자체 디스크에 두세요. 네트워크 공유(NFS·SMB) 폴더에서는 DB가 손상될 수 있습니다.

**업데이트**

```bash
docker compose pull && docker compose up -d
```

NAS 화면에서 설치하기, HTTPS 연결, 확장과 앱 설치, 백업과 복원, 문제 해결은 [사용 안내](guide.md)에 있습니다. 개발 문서는 [위키](https://gitea.nurilab.pe.kr/nuricom/onelink/wiki/Home)에 있습니다.

## 문의하기

오류 신고, 기능 제안, 질문은 [이슈](https://github.com/zardkim/onelink/issues)에 남겨 주세요.

오류를 알릴 때는 OneLink 버전(`http://서버주소:12700/healthz`에서 확인), 설치한 장비, `docker compose logs onelink`의 내용을 함께 적어 주세요. 로그에 공개하기 싫은 주소가 있으면 지우고 올려 주세요.

## 라이선스

[MIT 라이선스](../LICENSE)로 배포합니다. 저작권 표시와 라이선스 문구를 남기면 자유롭게 쓰고, 고치고, 배포할 수 있습니다. 함께 쓰는 오픈소스와 글꼴에는 각자의 라이선스가 적용됩니다.
