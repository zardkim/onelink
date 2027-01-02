<!-- github-docs.sh가 루트의 README.en.md 로 만든 파일입니다. 직접 고치지 마세요. -->
# <img src="../assets/brand/app-icon.svg" alt="" height="32"> OneLink

[한국어](README.md) · **English**

A self-hosted bookmark page that runs in Docker on your NAS or Linux server. Keep the sites you use on one screen and open the same list from any device.

![OneLink board](../assets/screenshots/board-en.png)

## Highlights

### Opens your phone apps

Tap a bookmark and the **phone app opens**, whether it is YouTube, Coupang or your bank. Pick the app from a list of more than 200, and choose app or browser for each bookmark (app addresses are based on iPhone apps). Swipe a bookmark to add it to favorites or edit it, and install OneLink on your home screen like an app.

![Phone home screen, open in app menu and app list](../assets/screenshots/phone-en.webp)

### Polished themes

Mix a **Mac** or **Windows 11** look with light, dark or neon colors. Four wallpapers are included, or use your own photo. Your choice applies on both computers and phones.

![Mac light, Windows 11 light, Mac dark and Windows 11 neon themes](../assets/screenshots/themes-en.webp)

### Bookmarks in folders

Each category is a **folder** on your desktop that opens in a window. View every folder its own way, as icons, a list or cards, and give it an icon that fits. Drag folders and sites to move them. The Dock at the bottom holds your favorite, frequent and recent sites.

![Two folders open in windows, with the Dock](../assets/screenshots/folders-en.webp)

### Site checks

OneLink **checks whether your bookmarked sites still open.** Sites that are down and pages that are gone are listed with the reason, and their folder gets a yellow warning. You can also check everything right away with one button.

![Site status page](../assets/screenshots/check-en.webp)

### More features

- **Add in one click:** save the page you are viewing with the Chrome and Edge extension or a bookmark button. Titles and icons are fetched automatically.
- **Auto-categorize:** picks a category from your own bookmarks and built-in rules. AI is optional: Claude, ChatGPT, Gemini, or a local LLM. It can also categorize the bookmarks you already have.
- **Search and tags:** find sites by name, address or tag. Tags are added for you. Korean and English names of well-known sites match each other. If a site isn't in your bookmarks, search Google or Naver from the same box. Connect SearXNG to see both sets of results there.
- **Bookmark cleanup:** finds duplicate bookmarks. Administrators can restore deleted items from the trash for 30 days.
- **Hidden category:** each account has one. It opens only with a 6-digit PIN and stays out of search and statistics.
- **Multiple users:** each user has separate bookmarks, and can turn on a work space next to the personal one.
- **Offline:** see your last list even when the server is unreachable.
- **Your data:** scheduled backups that include folder positions and icons and restore from the settings page, plus import and export of browser bookmark HTML files.
- English and Korean

## Installation

**Requirements:** a Linux server or NAS (64-bit Intel/AMD or ARM) with Docker and Docker Compose

**Docker image:** [`zardkim/onelink`](https://hub.docker.com/r/zardkim/onelink) on Docker Hub

1. Create a folder and download the files.

   ```bash
   mkdir onelink && cd onelink
   curl -fO https://raw.githubusercontent.com/zardkim/onelink/main/.github/docker-compose.yml
   curl -f -o .env https://raw.githubusercontent.com/zardkim/onelink/main/env.example
   ```

2. Edit `.env` to change the port or the folder owner. The defaults work as they are.

   | Variable | Default | Description |
   |---|---|---|
   | `PORT` | `12700` | Port to open in the browser |
   | `PUID`, `PGID` | `1000` | User and group IDs that own the `./data` folder. **On a NAS, check them with `id username` and set them** |
   | `TZ` | `Asia/Seoul` | Time zone |

3. Start it.

   ```bash
   docker compose up -d
   ```

4. Open `http://your-server:12700` and create an account. The first account becomes the administrator, so **create it before you expose the server to the internet.**

All data is stored in the `./data` folder. Keep it on a local disk of the server. The database can be damaged on network shares (NFS or SMB).

**Updating**

```bash
docker compose pull && docker compose up -d
```

See the [User Guide](guide.en.md) for installing from a NAS interface, HTTPS, the extension and app, backup and restore, and troubleshooting. Developer documentation is in the [wiki](https://gitea.nurilab.pe.kr/nuricom/onelink/wiki/Home) (in Korean).

## Contact

Please use [Issues](https://github.com/zardkim/onelink/issues) for bug reports, feature requests, and questions.

For bugs, include the OneLink version (shown at `http://your-server:12700/healthz`), your device, and the output of `docker compose logs onelink`. Remove any addresses you do not want to make public.

## License

Released under the [MIT License](../LICENSE). You are free to use, modify, and distribute it as long as you keep the copyright and license notice. Bundled open-source components and fonts are covered by their own licenses.
