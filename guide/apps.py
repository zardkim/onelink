"""위키의 앱 목록을 apps/apps.json에서 만든다. 쓰기: python3 guide/apps.py ko|en"""
import json
import pathlib
import sys

ko = sys.argv[1] == "ko"
root = pathlib.Path(__file__).parent.parent
data = json.loads((root / "apps/apps.json").read_text())
groups = data["groups"]
total = sum(len(g["apps"]) for g in groups)
android = sum(len(a) > 3 for g in groups for a in g["apps"])
pick = lambda text: text.split("|")[0 if ko else 1]  # noqa: E731

if ko:
    print(f"""북마크를 추가하거나 수정할 때 **휴대폰에서 열기 → 앱 고르기**에 나오는 앱입니다. {data["updated"]}에 올린 목록에는 앱 **{total}개**가 있고, 그중 **{android}개**는 안드로이드에서도 열립니다. 고르는 방법은 [사용 안내](https://gitea.nurilab.pe.kr/nuricom/onelink/wiki/%EC%82%AC%EC%9A%A9-%EC%95%88%EB%82%B4)에 있습니다. 목록은 OneLink와 따로 업데이트됩니다(0.43.0부터).

- **아이폰:** 앱을 여는 주소입니다. **앱 스토어를 거침**은 바로 여는 주소를 찾지 못한 앱입니다. 앱 스토어 화면에서 **열기**를 누르거나 단축어를 만들어 바로 엽니다. `https://`로 시작하는 것은 앱이 등록한 웹 주소이며 0.44.0부터 씁니다.
- **안드로이드:** 누르면 Play 스토어의 앱 화면이 나옵니다. 앱이 없거나 바로 열 수 없을 때 OneLink도 이 화면을 엽니다. **웹으로 열림**은 아이폰에만 있거나 안드로이드용을 찾지 못한 앱입니다.
- **사이트:** 북마크의 주소가 이 사이트이면 앱을 먼저 권합니다. 앱 이름이 북마크 이름과 같아도 권합니다.

모든 앱을 휴대폰에서 눌러 보지는 못했습니다. 주소는 앱 회사가 바꿀 수도 있습니다. 열리지 않는 앱이나 넣고 싶은 앱은 [이슈](https://gitea.nurilab.pe.kr/nuricom/onelink/issues)로 알려 주세요.
""")
else:
    print(f"""These are the apps under **Opening on phones → Choose an app** when you add or edit a bookmark. The list published on {data["updated"]} has **{total} apps**, and **{android}** of them also open on Android. The [User Guide](https://gitea.nurilab.pe.kr/nuricom/onelink/wiki/User-Guide) explains how to choose one. The list is updated separately from OneLink (0.43.0 and later).

- **iPhone:** the address that opens the app. **Through the App Store** means we found no direct address. Tap **Open** on the App Store page, or make a shortcut that opens the app directly. Addresses that start with `https://` are web addresses the app has registered, used from 0.44.0.
- **Android:** the link goes to the app's Play Store page. OneLink opens the same page if the app is missing or can't be opened directly. **Opens the website** means the app is only on iPhone or we found no Android version.
- **Sites:** OneLink suggests the app when a bookmark's address is on one of these sites, or when the bookmark has the same name as the app.

We haven't tried every app on a phone, and companies can change these addresses. To report an app that doesn't open or ask for a new one, open an [issue](https://gitea.nurilab.pe.kr/nuricom/onelink/issues).
""")

print("| 분류 | 앱 |\n|---|---|" if ko else "| Category | Apps |\n|---|---|")
for g in groups:
    print(f"| {pick(g['group'])} | {len(g['apps'])} |")
for g in groups:
    print(f"\n## {pick(g['group'])}\n")
    print("| 앱 | 아이폰 | 안드로이드 | 사이트 |\n|---|---|---|---|" if ko else "| App | iPhone | Android | Sites |\n|---|---|---|---|")
    for url, name, *rest in g["apps"]:
        sites, pack, apple = (rest + [""] * 3)[:3]
        store = url.startswith("itms-apps://apps.apple.com/")
        iphone = f"[{'앱 스토어를 거침' if ko else 'Through the App Store'}]({url.replace('itms-apps', 'https')})" if store else f"`{url}`"
        if apple:
            iphone = f"`{apple.split(' ')[0].rstrip('*')}`"
        pack = pack.split(" ")[0]
        play = f"[Play 스토어](https://play.google.com/store/apps/details?id={pack})" if ko else f"[Play Store](https://play.google.com/store/apps/details?id={pack})"
        web = "웹으로 열림" if ko else "Opens the website"
        print(f"| {pick(name)} | {iphone} | {play if pack else web} | {', '.join(s.lstrip('=') for s in sites.split())} |")
