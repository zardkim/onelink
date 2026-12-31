"""앱 목록을 검사하고, 바뀌었으면 번호와 날짜를 올린다. 쓰기: backend/.venv/bin/python apps/release.py"""
import datetime
import json
import pathlib
import re
import subprocess
import sys

root = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(root / "backend"))
from app import app_list  # noqa: E402

file = root / "apps/apps.json"
text = file.read_text("utf-8")
data = json.loads(text)
_, wrong = app_list.check(data)
urls = [row[0] for g in data["groups"] for row in g["apps"]]
wrong += sorted({f"같은 주소가 두 번 있음: {u}" for u in urls if urls.count(u) > 1})
if wrong:
    sys.exit("\n".join(wrong))

old = subprocess.run(["git", "show", "HEAD:apps/apps.json"], cwd=root, capture_output=True, text=True)
before = json.loads(old.stdout) if old.returncode == 0 else {"revision": data["revision"] - 1, "groups": None}
if before["groups"] == data["groups"]:
    print(f"커밋한 목록과 같습니다. {len(urls)}개, {before['revision']}번")
else:
    revision, today = before["revision"] + 1, datetime.date.today().isoformat()
    text = re.sub(r'"revision": \d+', f'"revision": {revision}', text, count=1)
    file.write_text(re.sub(r'"updated": "[^"]*"', f'"updated": "{today}"', text, count=1), "utf-8")
    print(f"{len(urls)}개, {revision}번 ({today}). 커밋해 Gitea와 GitHub에 올리세요.")
