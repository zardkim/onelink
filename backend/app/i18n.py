"""서버가 만드는 문구의 번역. 코드에는 한국어로 쓰고, 응답을 내보낼 때 요청한 언어로 바꾼다.

DB와 로그에는 한국어 원문이 남으므로 사용자마다 다른 언어로 볼 수 있다.
언어를 추가하려면 MESSAGES에 표를 하나 더 둔다. {}에는 숫자나 이름이 들어간다.
"""

import re
from contextvars import ContextVar
from functools import lru_cache

NAMES = {"ko": "Korean", "en": "English"}
language: ContextVar[str] = ContextVar("language", default="ko")

MESSAGES: dict[str, dict[str, str]] = {"en": {
    "옮길 카테고리를 골라 주세요.": "Choose a category to move to.",
    # 입력값
    "{}: 내용을 입력해 주세요.": "{}: this is required.",
    "{}: {}자 이상 입력해 주세요.": "{}: enter at least {} characters.",
    "{}: {}자까지 쓸 수 있습니다.": "{}: use at most {} characters.",
    "{}: 입력한 내용을 확인해 주세요.": "{}: check what you entered.",
    "아이디": "Username", "비밀번호": "Password", "새 비밀번호": "New password", "이름": "Name", "주소": "Address",
    "색상": "Color", "API 키": "API key", "입력값": "Input",
    "아이디는 2~32자의 글자, 숫자, 점, 밑줄, 빼기만 쓸 수 있습니다.":
        "Usernames are 2 to 32 letters, digits, dots, underscores or hyphens.",
    "앱 주소는 youtube:// 같은 형식으로 적어 주세요.": "Enter an app address such as youtube://.",
    "주소 형식이 올바르지 않습니다.": "This isn't a valid address.",
    "http 또는 https 주소만 등록할 수 있습니다.": "Only http and https addresses can be added.",
    "아이디나 비밀번호가 들어간 주소는 등록할 수 없습니다.": "Addresses that contain a username or password can't be added.",
    "주소에 사이트 이름이 없습니다.": "The address has no site name.",
    "사이트 이름이 올바르지 않습니다.": "The site name isn't valid.",
    # 요청
    "다른 사이트에서 보낸 요청은 처리하지 않습니다.": "Requests from other sites aren't accepted.",
    "파일이 너무 큽니다. 20MB까지 올릴 수 있습니다.": "The file is too large. The limit is 20 MB.",
    "없는 기능입니다.": "There is no such feature.",
    "파일이 없습니다.": "File not found.",
    "사진을 읽지 못했습니다. JPG, PNG, WebP 파일을 골라 주세요.": "Couldn't read the photo. Choose a JPG, PNG or WebP file.",
    "사진이 없습니다.": "There is no photo.",
    # 계정
    "이 기능은 확장 프로그램에서 쓸 수 없습니다.": "This isn't available to the extension.",
    "로그인이 필요합니다.": "Please log in.",
    "연결이 끊어졌습니다. 다시 연결해 주세요.": "The extension was disconnected. Please connect it again.",
    "관리자만 할 수 있습니다.": "Only administrators can do this.",
    "시도가 너무 많습니다. 잠시 후 다시 해 주세요.": "Too many attempts. Please try again later.",
    "이미 사용 중인 아이디입니다.": "This username is already taken.",
    "이미 관리자 계정이 있습니다.": "An administrator account already exists.",
    "회원가입을 받지 않고 있습니다.": "Sign-up is closed.",
    "아이디 또는 비밀번호가 맞지 않습니다.": "The username or password is incorrect.",
    "현재 비밀번호가 맞지 않습니다.": "The current password is incorrect.",
    "사용자를 찾을 수 없습니다.": "User not found.",
    "관리자가 한 명은 있어야 합니다.": "There must be at least one administrator.",
    # 웹 검색
    "구글": "Google", "네이버": "Naver", "찾는 말": "Search text",
    "SearXNG가 연결되어 있지 않습니다.": "SearXNG isn't connected.",
    "SearXNG가 OneLink와 같은 장비에 있으면 localhost 대신 host.docker.internal을 적어 주세요.":
        "If SearXNG runs on the same machine as OneLink, enter host.docker.internal instead of localhost.",
    "SearXNG에 접속할 수 없습니다. 주소와 네트워크 연결을 확인해 주세요.": "Couldn't reach SearXNG. Check the address and the network connection.",
    "SearXNG가 요청을 거부했습니다. settings.yml의 search.formats에 json을 넣고 다시 시작해 주세요.":
        "SearXNG refused the request. Add json to search.formats in settings.yml and restart it.",
    "SearXNG가 요청을 제한했습니다. SearXNG의 limiter 설정을 확인해 주세요.": "SearXNG is limiting requests. Check its limiter setting.",
    "SearXNG의 답이 아닙니다. 주소를 확인하고, 앞에 로그인 화면이 있으면 OneLink가 바로 접속할 수 있는 주소를 적어 주세요.":
        "The reply didn't come from SearXNG. Check the address. If it is behind a login page, enter an address OneLink can reach directly.",
    "SearXNG가 {}에서 결과를 받지 못했습니다. 잠시 막힌 것일 수 있습니다.": "SearXNG got no results from {}. It may be blocked for a while.",
    "이 SearXNG에는 {} 엔진이 없습니다.": "This SearXNG has no {} engine.",
    # 북마크
    "카테고리를 찾을 수 없습니다.": "Category not found.",
    "북마크를 찾을 수 없습니다.": "Bookmark not found.",
    "설정에서 업무 공간을 먼저 켜 주세요.": "Turn on the work space in Settings first.",
    "다른 카테고리를 골라 주세요.": "Choose a different category.",
    "검사에서 제외한 사이트입니다.": "This site is excluded from checks.",
    "아이콘이 없습니다.": "Icon not found.",
    "남길 항목은 지울 수 없습니다.": "The bookmark you're keeping can't be deleted.",
    "북마크를 찾을 수 없습니다. 목록을 새로 고쳐 주세요.": "Bookmark not found. Please refresh the list.",
    "그 사이 주소가 바뀐 북마크가 있습니다. 목록을 새로 고쳐 주세요.":
        "A bookmark's address changed in the meantime. Please refresh the list.",
    "북마크를 찾지 못했습니다. 브라우저에서 내보낸 HTML 파일인지 확인해 주세요.":
        "No bookmarks found. Check that this is an HTML file exported from a browser.",
    "한 번에 {}개까지 가져올 수 있습니다.": "You can import up to {} bookmarks at a time.",
    "가져온 북마크": "Imported bookmarks", "업무": "Work",
    # 사이트 상태
    "인증서에 문제가 있습니다": "Problem with the certificate",
    "사이트 이름을 찾을 수 없습니다": "Site name not found",
    "응답이 없습니다": "No response",
    "연결을 거부했습니다": "Connection refused",
    "연결할 수 없습니다": "Can't connect",
    "페이지가 없습니다 ({})": "Page not found ({})",
    "사이트 오류 ({})": "Site error ({})",
    "Cloudflare가 사이트 서버에 연결하지 못했습니다 ({})": "Cloudflare couldn't reach the site's server ({})",
    "Cloudflare가 사람인지 확인하는 사이트입니다": "Cloudflare asks visitors to prove they're human",
    "서버의 통신망에서 연결이 끊깁니다. 브라우저에서는 열릴 수 있습니다":
        "The server's network cuts the connection. It may open in your browser",
    "로그인이 필요하거나 서버의 접속을 막습니다 ({})": "Needs a login or blocks this server ({})",
    "보안 정책상 서버가 접속하지 않는 주소입니다": "The server doesn't connect to this address for security reasons",
    "로그인이 필요한 사이트로 보입니다": "Seems to need a login",
    # AI
    "모델": "Model", "로컬 LLM": "Local LLM",
    "고를 수 없는 AI입니다.": "This AI can't be selected.",
    "모델을 골라 주세요.": "Choose a model.",
    "API 키를 입력해 주세요.": "Enter an API key.",
    "API 키가 맞지 않습니다.": "The API key is incorrect.",
    "API 키의 형식이 맞지 않습니다.": "The API key isn't in the right format.",
    "이 API 키로는 고른 모델을 쓸 수 없습니다.": "This API key can't use the selected model.",
    "고른 모델을 찾을 수 없습니다.": "The selected model was not found.",
    "LLM 서버 주소를 http://192.168.0.10:11434 형식으로 적어 주세요.": "Enter the LLM server address like http://192.168.0.10:11434.",
    "이 주소에서 모델 목록을 찾을 수 없습니다. OpenAI 호환 API의 주소인지 확인해 주세요.":
        "No model list was found at this address. Check that it's the address of an OpenAI-compatible API.",
    "AI 사용 한도를 넘었습니다. 잠시 후 다시 하거나 제공사 콘솔에서 한도를 확인해 주세요.":
        "The AI usage limit was exceeded. Try again later or check your limits in the provider's console.",
    "AI 계정의 크레딧이 부족합니다.": "The AI account doesn't have enough credits.",
    "AI가 요청을 처리하지 못했습니다. ({})": "The AI couldn't process the request. ({})",
    "AI의 응답이 늦어 중단했습니다.": "The AI took too long to respond.",
    "AI 서버에 연결할 수 없습니다. 주소와 네트워크 연결을 확인해 주세요.":
        "Can't connect to the AI server. Check the address and the network connection.",
    "AI를 호출하지 못했습니다.": "The request to the AI failed.",
    "AI의 답을 읽지 못했습니다.": "The AI's answer couldn't be read.",
    "AI가 분류를 마치지 못했습니다. ({})": "The AI couldn't finish categorizing. ({})",
    "AI가 꺼져 있습니다.": "The AI is turned off.",
    # 확장 프로그램
    "이 서버에는 확장 프로그램 파일이 없습니다.": "This server doesn't have the extension files.",
    "연결 코드가 맞지 않거나 시간이 지났습니다. 새 코드를 만들어 주세요.":
        "The connection code is incorrect or has expired. Please create a new one.",
    "브라우저 확장": "Browser extension",
    "연결을 찾을 수 없습니다.": "Connection not found.",
    # 앱 목록
    "새 앱 목록을 받지 못했습니다. 지금 있는 목록을 계속 씁니다.": "Couldn't get the new app list. The current list stays in use.",
    "새 앱 목록을 저장하지 못했습니다. 디스크 공간과 폴더 권한을 확인해 주세요.": "Couldn't save the new app list. Check disk space and folder permissions.",
    # 백업
    "백업하지 못했습니다. 디스크 공간과 폴더 권한을 확인해 주세요.": "The backup failed. Check disk space and folder permissions.",
    "디스크 공간과 폴더 권한을 확인해 주세요.": "Check disk space and folder permissions.",
    "DB가 손상되어 백업하지 못했습니다.": "The database is damaged, so it couldn't be backed up.",
    "{}에 {} 파일이 없습니다.": "There is no file {1} in {0}.",
    "OneLink 백업 파일이 아니거나 손상되었습니다.": "This isn't a OneLink backup, or it's damaged.",
    "백업 파일이 손상되었습니다.": "The backup file is damaged.",
    "더 새 버전의 OneLink에서 만든 백업입니다. OneLink를 먼저 업데이트해 주세요.":
        "This backup was made by a newer version of OneLink. Update OneLink first.",
    "백업 파일이 너무 큽니다.": "The backup file is too large.",
    "백업에 로그인할 수 있는 관리자 계정이 없어 되돌리지 않았습니다.": "Nothing was restored, because the backup has no active administrator account.",
    "되돌리지 못했습니다. 디스크 공간과 폴더 권한을 확인해 주세요.": "The restore failed. Check disk space and folder permissions.",
    "백업으로 되돌리는 중입니다. 잠시 후 다시 해 주세요.": "Restoring from a backup. Please try again in a moment.",
    "화면 배치가 너무 큽니다.": "The screen layout is too large.",
    "백업 파일이 없습니다.": "There are no backup files.",
    "{}(으)로 되돌렸습니다. 서버를 다시 시작하고 로그인해 주세요.": "Restored from {}. Start the server again and log in.",
    # 자동 분류가 권하는 새 카테고리 이름
    "사이트 이름": "Site name",
    "잠긴 카테고리입니다. 비밀번호를 먼저 입력해 주세요.": "This category is locked. Enter its PIN first.",
    "계정 비밀번호가 맞지 않습니다.": "The account password is incorrect.",
    "히든": "Hidden",
    "이미지를 읽지 못했습니다. PNG, JPG, WebP, GIF, ICO 파일을 골라 주세요.": "Couldn't read this image. Choose a PNG, JPG, WebP, GIF or ICO file.",
    "이 주소에서 이미지를 가져오지 못했습니다. 주소를 확인하거나 파일로 올려 주세요.": "Couldn't get an image from this address. Check it, or upload a file instead.",
    "웹 페이지의 주소입니다. 이미지를 마우스 오른쪽 단추로 눌러 이미지 주소를 복사해 주세요.": "This is the address of a web page. Right-click the image and copy the image address.",
    "추천 사이트": "Recommended",
    "서버포럼": "Server Forum",
    "히든 카테고리가 아닙니다.": "This isn't the hidden category.",
    "히든 카테고리는 삭제할 수 없습니다.": "The hidden category can't be deleted.",
    "히든 카테고리는 개인 공간에만 둘 수 있습니다.": "The hidden category can only be in the personal space.",
    "비밀번호를 먼저 정해 주세요.": "Set a PIN first.",
    "비밀번호가 맞지 않습니다.": "The PIN is incorrect.",
    "휴지통에 없는 항목입니다. 목록을 새로 고쳐 주세요.": "This item is no longer in the trash. Refresh the list.",
    "AI": "AI", "개발": "Development", "디자인": "Design", "서버·NAS": "Servers & NAS", "뉴스": "News", "쇼핑": "Shopping",
    "금융": "Finance", "공공기관": "Government", "동영상": "Videos", "음악": "Music", "커뮤니티": "Community", "교육": "Education",
    "여행": "Travel", "요리·건강": "Food & Health", "게임": "Games", "업무 도구": "Work tools",
}}


def pick(header: str | None) -> str:
    """Accept-Language에서 처음 맞는 언어. 아는 언어가 하나도 없으면 영어, 헤더가 없으면 한국어"""
    wanted = [part.split(";")[0].strip().split("-")[0].lower() for part in (header or "").split(",")]
    wanted = [w for w in wanted if w and w != "*"]
    return next((w for w in wanted if w in NAMES), "en" if wanted else "ko")


@lru_cache
def _patterns(lang: str) -> list[tuple[re.Pattern, str]]:
    return [(re.compile("(.+?)".join(map(re.escape, key.split("{}")))), value)
            for key, value in MESSAGES[lang].items() if "{}" in key]


def t(text: str, lang: str | None = None) -> str:
    lang = lang or language.get()
    table = MESSAGES.get(lang)
    if not table or not text:
        return text
    if text in table:
        return table[text]
    for pattern, value in _patterns(lang):
        if match := pattern.fullmatch(text):
            return value.format(*(table.get(part, part) for part in match.groups()))
    return text
