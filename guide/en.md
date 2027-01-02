[한국어](%EC%82%AC%EC%9A%A9-%EC%95%88%EB%82%B4) · For installation, see the [README](https://gitea.nurilab.pe.kr/nuricom/onelink/src/branch/main/README.en.md).

## Installing from a NAS interface

In tools that support Compose, such as Synology Container Manager or Portainer, create a new project and paste the contents of [`docker-compose.yml`](https://gitea.nurilab.pe.kr/nuricom/onelink/src/branch/main/docker-compose.yml). Data is stored in `data` inside the project folder. Keep that folder on a local disk of the NAS. The database can be damaged on network shares (NFS or SMB).

## HTTPS

Point your domain to `http://your-server:12700` in your reverse proxy. Nothing needs to change in OneLink. If the proxy sends the headers below, the login cookie becomes HTTPS-only.

```nginx
location / {
    proxy_pass http://127.0.0.1:12700;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto $scheme;
    client_max_body_size 20m;
}
```

`client_max_body_size` limits the size of uploaded files. If your backup file is larger than 20 MB, raise it before you use **Restore from a file**, or restore with the commands below.

## Updating

```bash
docker compose pull && docker compose up -d
```

If an update changes the data structure, OneLink makes a backup at startup before applying it. To stay on one version, change `latest` in `docker-compose.yml` to a version such as `0.6.0`.

## Backup and restore

Use **Settings → Server → Backup and restore**. One backup file holds every user's bookmarks, categories, tags, folder positions and icons, windows and views, themes, background photos, site icons and the server settings.

- **Automatic backup:** choose daily, weekly or monthly and set the time. The default is every day at 4 am. If the server was off at that time, it makes the backup once it is running again. The time zone comes from `TZ` in `.env`.
- **Back up now:** makes one right away. You can download or delete backups in the list.
- **How many are kept:** the latest 3 in `./data/backups`, counting automatic and manual backups and those made before an update or a restore. A new one replaces the oldest. They are on the same disk, so download one now and then and keep it elsewhere.
- **Restore:** press **Restore** in the list, or upload a downloaded file with **Restore from a file**. Everything is replaced with the contents of the backup, and everyone has to sign in again. The state just before the restore is kept as a backup. `.db` backups made up to 0.38.0 also work, but they don't contain folder positions or background photos.

Backup files contain password hashes. AI API keys in them are encrypted.

Do not copy `onelink.db` directly while the server is running. Recent changes may be missing.

If you can't open OneLink, stop the server and restore with these commands:

```bash
docker compose down
docker compose run --rm onelink python -m app.backups             # list backups
docker compose run --rm onelink python -m app.backups FILENAME    # restore that backup (latest = most recent)
docker compose up -d
```

**Moving to a new server:** install OneLink on the new server, create an administrator account, and upload the backup file with **Restore from a file**. From then on, sign in with your accounts from the old server. Enter AI API keys again on the new server, or stop it and copy `data/secret.key` as well to keep them.

## The bookmark screen

Each category is a folder on the desktop. Click a folder to open it in a window. Favorite sites sit next to the folders, so you can open them directly. **Favorites** (the star) in the top bar opens a window with only your favorites. New accounts start with Server Forum and OneLink in a **Recommended** folder. Delete them if you don't need them. A yellow number on a folder is how many of its sites don't open.

**Windows:** you can have several open at once. Drag the title bar to move one, or an edge to resize it. The title bar buttons close, minimize and maximize. Double-click the title bar to maximize, or press `Esc` to close. Click the folder again to bring back a minimized window. Click OneLink at the left of the top bar to hide every window and show the desktop. Each device remembers positions and sizes. A new device starts with the layout last used on the same kind of device (computer or phone). Open windows stay when you reload, and a new tab starts with an empty desktop.

**Search** is in the middle of the top bar. You can also press `/`. Results appear right below it. Pick one with the arrow keys and press `Enter` to open it. Search covers names, addresses, tags and category names. Korean and English names of well-known sites match each other, so `google` finds 구글 and `플렉스` finds Plex.

**Web search:** as you type, **Search Google** and **Search Naver** appear below the results. They open in a new tab. If nothing in your bookmarks matches, pressing `Enter` searches Google. Nothing you type is sent to Google or Naver until you choose one.

**See results inside OneLink (SearXNG):** if you run your own SearXNG, an administrator can enter its address in Settings → Search and tags → **Web search connection**. Then **Search Google and Naver** in the search box shows bookmarks, Google results and Naver results in separate sections below it. If nothing in your bookmarks matches, just press `Enter`.

- Turn on JSON output in SearXNG's `settings.yml` and restart SearXNG.

  ```yaml
  search:
    formats:
      - html
      - json
  ```

- Enter an address such as `https://search.example.com` or `http://192.168.0.10:8080`. With https, the certificate must be a trusted one, not self-signed.
- If SearXNG runs on the same machine as OneLink, enter an address such as `http://host.docker.internal:8080` instead of `localhost`.
- OneLink can't get past a login page in front of SearXNG. Enter an address it can reach directly, such as the local network one.
- If Google or Naver blocks SearXNG for a while, only that section shows a notice. Choose **More on…** below it to search on the site itself.

**Tags** are added to new bookmarks automatically. If you type your own, only those are used. Separate them with a comma or `Enter`, or click one you already use. Click the search box to see your most used tags, or type `#movies` to list only bookmarks with that tag. For a tag with a space, type an underscore, as in `#family_trip`. Tags are kept when you export and import a bookmark file.

**Automatic tags** come from what each site is about. If an administrator has turned AI on, the AI writes them. Otherwise they come from the type of well-known sites and the words a site lists about itself, so some sites get none. Bookmarks imported from a file only get the type of site.

- For bookmarks you already have, press **Settings → Search and tags → Create tags** to tag everything that has no tags. Turn on **Also add to bookmarks that have tags** to add to the tags already there. It covers the current space, personal or work.
- If you don't like the result, press **Undo the new tags**. You can undo until you reload the page.
- For a single bookmark, press **Create tags** in its edit window.
- To stop tagging, turn off **Tag new bookmarks automatically** on the same page. Bookmarks in the hidden category are never tagged.
- When AI is used, the site's address, title and description and the tags you use are sent. The part of the address after the question mark is removed, and local network addresses are never sent.

**Settings → Search and tags** shows how many bookmarks are indexed and every tag you use. Type a word there to see which names and tags match. The index updates by itself whenever bookmarks change. If search results look wrong, press **Rebuild index**. Bookmarks in the hidden category are never indexed.

**Check** is the pulse icon in the top bar. It asks first, then checks every site in the current space and shows how many are left. To check one category, use **Check this category** in the folder's menu.

**On a phone** a folder fills the screen. Close it with Back or the close button. The search row stays at the top as you scroll, and a **Back to top** button appears at the bottom right once you are far down.

**View** a folder as icons, a list or cards with the buttons in its window. Cards also show the site's status and your last visit. Each folder remembers its view. Views and the Dock state are kept separately on each device. Whether favorites sit on the desktop is the same on every PC and set separately on phones.

**Adding a category:** press the folder button, **New category**, in the top bar, or right-click an empty part of the desktop and choose **New category**. On a phone, tap **New category** after the last folder. Choose a name, color and icon. You can also create one while adding a bookmark.

**Folders per row on phones:** choose 2 (default), 3 or 4 in **Settings → Display and language → Desktop**, or in the menu that opens when you hold an empty part of the desktop. Each device remembers its own choice.

**Folder icons:** choose **Change icon** in the folder's menu. Icons that fit the category name are suggested first, and you can search more than 100 icons by name. You can also add your own with **Upload image** or **Image link**. The icon or image you choose is shown instead of the folder picture. PNG, JPG, WebP, GIF and ICO files work, but SVG doesn't. Linked images are stored on the server too, and are included in backups.

**Menus** open with a right-click on a bookmark or folder, or with the `⋯` button in a window. On a phone, press and hold instead. For a bookmark you can copy the address, edit, add to favorites, move to a category, check and delete. For a folder you can add a bookmark, check, sort, edit, reorder and delete. On an empty part of the desktop, the menu sorts folders, sorts bookmarks in all folders, removes favorites from the desktop, hides the Dock, and opens the theme and wallpaper settings. Hold `Shift` while right-clicking for the browser's own menu.

**Swiping bookmarks on a phone:**

| Gesture | Result |
|---|---|
| Swipe right | Adds the bookmark to favorites, or removes it if it is already there. |
| Swipe left | Shows icons to edit, check and move to a category. |
| Press and hold | Opens the rest of the menu, such as copy address, reorder and delete. |

To close an open row, tap its name or scroll. Bookmarks in the hidden category can't be swiped right. In the Dock and on the site status page, press and hold still opens the full menu.

**Sort** a category by your own order, name, date added or visits, each of the last three ascending or descending, with the sort button in its window or **Sort** in the folder's menu. Each category keeps its own setting on all your devices. Next to the window title, `Name ↑` means ascending and `Name ↓` descending. To change every category in the space at once, choose **View → Sort bookmarks in all folders** in the top bar. Your own order is kept, so you can always go back to it.

**Arrange the desktop:** drag folders and favorite sites anywhere you like. The arrangement is saved to your account, so it is the same on every PC, and a PC that is already open follows within a few seconds. On a smaller screen only the icons that don't fit are moved into view, and their places on the larger screen are kept. Until you move an icon, or after **Tidy up icons**, the icons line up to fit the height of the screen. To put folders in order by name or date added, right-click an empty part of the desktop and choose **Sort folders**. The same menu can undo it. To line icons up again without changing the order, right-click an empty part of the desktop and choose **Tidy up icons**. These places are separate from the category order. To change the order used on phones and in category lists, use **Move earlier** and **Move later** in the folder's menu.

**Drag** a bookmark inside its window to reorder it, or onto a folder or another window to move it. You can only reorder a category that is sorted by **My order**. On a phone, turn on **Change order** in the bookmark's menu first, and use **Move earlier** and **Move later** in the folder's menu to reorder folders.

**Site status** appears on the corner of the icon. Sites that work have no mark. Folders show the number of sites that don't open in a yellow warning badge.

| Mark | Meaning |
|---|---|
| `!` Down | Couldn't be reached twice in a row, or the site returned an error |
| `×` Not found | The page doesn't exist |
| `?` Restricted | Needs a login or blocks the server. It may still open in your browser. Includes sites where Cloudflare checks that you're human, and sites cut off by the server's network |

Sites that are down (`!`) or missing (`×`) are grouped under **Sites that don't open** at the bottom of their category. The group is folded until you click it, and search results always show everything. They go back to their place when they open again. Click the count of sites that don't open next to the title to see them all together.

- **Retries:** a site that can't be reached is tried up to four times with short pauses. Sites that went down within the last day are checked again every 30 minutes.
- **Check now** in the bookmark menu checks the site right away and refreshes its icon. A site that doesn't respond takes about 20 seconds. If no new icon is found, the old one stays.
- **Mark as OK:** if a site has a `?` but opens fine for you, choose this in the bookmark menu or on the Site status page. It then shows as OK after later checks too, and you'll be told if it goes down or the page disappears. It only affects your account, and the same menu undoes it.

Rest the mouse on a button or bookmark to see what it is.

When you add or edit a bookmark, type part of a name in the **Category** box to find it. If the name doesn't exist, you can create it right there.

**Opening on phones:** when you add or edit a bookmark, expand **Opening on phones** to decide what a tap does on a phone. You set this for each bookmark. Computers always use the browser.

- **Ask me each time** (default): choose from a menu on every tap. Appears once you choose an app.
- **Open the app:** opens the app without asking. Appears once you choose an app.
- **Open in the browser:** opens the website without asking. You don't need to choose an app. Use it for sites that open an app by themselves.
- To open it the other way once, long-press the bookmark and choose from the menu.
- **Choose an app:** more than 200 apps are grouped into categories such as Shopping, Money and payments, and NAS and router. Pick one from the category box at the top. You can also search by name. An app that matches the site address or bookmark name is shown at the top. See the [App List](https://gitea.nurilab.pe.kr/nuricom/onelink/wiki/App-List) for all of them.
- **Apps that open through the App Store:** for some apps, such as ipTIME Mobile Manager, DS finder and Synology Photos, we found no address that opens them directly. Their App Store page opens instead; tap **Open** there. The form tells you when you choose one.
- **Apps that open through a web address (iPhone):** some apps, such as Battle.net, Steam and STOVE, have registered their web addresses with Apple. OneLink uses those addresses to open them directly. Without the app, the website opens in a new tab.
- **Opening directly with a shortcut (iPhone and iPad):** the Shortcuts app can open these apps, and apps that aren't in the list, without the App Store.
  1. Choose the app, or press **Enter an app address**, then press **Open directly with a shortcut**.
  2. In the **Shortcuts** app on your iPhone, create a shortcut, add the **Open App** action and choose the app.
  3. Rename the shortcut to exactly the **Shortcut name** in the form.
  4. Press **Test the app**, then save. The Shortcuts app may appear for a moment.

  Each device needs a shortcut with the same name. This doesn't work on Android.
- **Reporting a problem:** if OneLink is still on the screen a few seconds after you tap an app, **Didn't the app open?** appears. If the app is installed but your phone says the address is invalid, press **Report on GitHub**. A prefilled post opens on GitHub; sign in and submit it. It contains only the app name, the first part of the app address (`example://`), the device type and the OneLink version, never your bookmark's address. Anyone can read posts on GitHub.
- **App list updates:** the app list is updated separately from OneLink. Once a day the server checks the OneLink repository on GitHub and gets the new list if there is one, so new apps appear without updating OneLink. No bookmarks or user details are sent. Administrators can check right away or turn automatic updates off in **Settings → Server → Phone app list**. Without an internet connection, the server uses the list that comes with OneLink.
- The report is also saved on the server. Administrators see it in **Settings → Server → App link problems** and can post it to GitHub themselves.
- If an app isn't in the list, press **Enter an app address** and type its address in a form like `youtube://`. To have an app added to the list, open an [issue](https://gitea.nurilab.pe.kr/nuricom/onelink/issues).
- **Android:** the app you choose opens on Android too. If it's missing or can't be opened directly, its Play Store page appears. Install it or tap **Open** there. Apps that exist only on iPhone open as websites. For an app that isn't in the list, choose to enter the address yourself and paste its Play Store link. It then opens through the store page.
- Companies can change the addresses that open their apps. Press **Test the app** on your phone before saving.
- OneLink can't tell whether an app is installed. If it isn't, your phone says it can't open the address.
- On an iPhone, opening in the browser shows an empty tab for about a second. This keeps the link from being handed to the installed app.

**Recent searches:** click the search box to see up to 10 recent searches. Searches without results are kept only if you searched the web for them. Remove one with `×`, or all with **Clear all**. They are stored only in this browser and erased when you sign out.

## Hidden category

Each account has one **Hidden** category, marked with a lock. The first time you click it, you set a 6-digit PIN. After that, its bookmarks only show once you enter the PIN. While it is open, you can add bookmarks or move them in as with any other category.

- **Open it** by clicking the folder and entering the PIN. It opens only in the page you are using. It locks again when you reload, click the lock, or don't use the page for 10 minutes. After 5 wrong tries, wait 5 minutes.
- **If you forget the PIN,** choose **I forgot the PIN** and set a new one with your account password.
- **To change the PIN, name or color,** open the category and use its menu. There is only one, so you can't add another, delete it or move it to the work space.

Even while the category is open, its bookmarks don't appear in search and recent searches, favorites, Frequent, Recent, the Dock, statistics, the duplicate check, AI categorizing, site status and automatic checks, exports, the browser extension, or the offline list. Moving a bookmark in erases its visit history, and none is recorded after that.

Good to know:

- The category name stays visible while locked. Use a plain name if you want to hide that too.
- Only OneLink hides them. Sites you open still appear in your browser's history.
- They are not encrypted in the database or backups, so anyone who can read the server's files can read them.
- Exports leave them out. To export them, move them to another category first.

## Trash

Deleted bookmarks and categories stay in the trash for 30 days, including those removed by the duplicate check. Administrators can restore them or delete them permanently in **Settings → Trash**. Other users don't see this page.

- The trash holds what every user deletes, so administrators can see the names and addresses of bookmarks other users deleted. For items from the hidden category, the name and address aren't shown.
- Restored items go back to their owner's original category. If it no longer exists, it is created again with the same name.
- Deleting a user erases that user's bookmarks right away. They don't go to the trash.

## Duplicate check

**Tools → Duplicate check** checks the current space as soon as you open it. **Check again** runs it once more.

| Group | Meaning |
|---|---|
| Same address | Identical, or only a trailing `/` or tracking values such as `utm_` differ |
| Similar address | Only `http`/`https` or `www.` differs |
| Same site, same name | Different addresses on one site with the same name |

Choose the one to keep and delete the rest, or choose to keep them all. You can show the kept groups again later. Importing a file already skips addresses you have, so there may be no duplicates right after an import.

## Site name

Administrators can replace the name OneLink with their own, up to 30 characters, in **Settings → Server → Site name**. It changes the name at the top left, in the browser tab, on the sign-in page and for newly installed apps, for all users.

## Frequent and Recent

The **Dock** at the bottom of the screen has up to three labelled groups, from the left: **Favorites**, **Frequent** and **Recent**. If there is no visit history or it is turned off, only Favorites is shown. A site already shown in one group is left out of the groups after it. Frequent shows sites you have opened at least twice, ordered by how often you visit. Sites you stop visiting gradually drop back. On a phone, swipe the Dock sideways to see more.

- Only sites opened from OneLink count. Addresses you type yourself, or open from the browser's own menu with `Shift` + right-click, are not recorded.
- For each bookmark, OneLink saves only the **last visit time** and **how often you visit**. Other users never see this on their screens, but it is stored in the server's database and backup files.
- To remove one site, right-click or long-press its icon in the Dock and choose **Remove from visit history**.
- To clear everything or turn recording off, go to Settings → Bookmarks → Visit history. When it is off, the Dock shows your favorites.

## Profile

The round icon at the right of the top bar lets you change the color (light, dark or neon) and language, open your account page or log out. Color and language apply on every device signed in to this account.

## Theme, wallpaper and Dock

- **Theme:** choose Mac (default) or Windows 11 in Settings → Display and language. It applies on every device signed in to this account. In the Windows 11 theme the top bar is a taskbar that shows your open windows, and folders start from the left. The Dock is the same in both.
- **Hide the Dock** with the arrow at its right end or the **View** menu. The arrow at the bottom of the screen brings it back.
- For the **wallpaper**, pick one of four pictures or upload a photo in Settings → Display and language. JPG, PNG and WebP files up to 20 MB are accepted. Photos are resized, and details such as the location are removed before saving. Only you can see your photo.
- Very short screens, such as a phone on its side, have no wallpaper or Dock. There, the bar chart and clock icons in the top bar open your frequent and recent sites.

## Statistics and About

**Settings → Statistics** shows how many bookmarks, categories and favorites you have, bookmarks by category, bookmarks added in the last 12 months, site status, sites with the most bookmarks, and frequent bookmarks. If you use the work space, its bookmarks are counted too. Frequent bookmarks don't appear when visit history is off. Administrators also see the number of users, the total number of bookmarks and the database size.

Open **Help** from the profile icon in the top bar or from Settings. It explains each feature with pictures and can be searched.

**Settings → About** shows the OneLink version, links to the user guide and source code, the license, and the open-source software included.

## Installing as an app

Browsers only allow app installation over HTTPS, or on `localhost` of the machine that runs the server.

| Address | Bookmarks | Browser extension | App and offline use |
|---|---|---|---|
| `http://localhost:12700` (on the server itself) | Yes | Yes | Yes |
| `http://NAS-IP:12700` (from another device) | Yes | Yes | No |
| `https://your-domain` | Yes | Yes | Yes |

- Android: Settings → App and extension. After that, OneLink appears in the share menu of other apps so you can add bookmarks directly.
- iPhone: in Safari, tap the share button → Add to Home Screen. Web apps on iPhone cannot receive shares, so paste the address to add a bookmark.
- The dot in the top bar shows the server connection: green is online, red is offline. Click it to reconnect right away.
- When the server is unreachable, the dot turns red and the last list is shown read-only. Logging out removes the list stored on the device.

## Browser extension

1. Download the file from Settings → App and extension and unzip it.
2. Open `chrome://extensions` (`edge://extensions` in Edge), turn on developer mode, and load the unzipped folder.
3. Enter the connection code created in Settings into the extension.

**Updating:** the extension tells you when a new version is available. Press **Update** and, the first time only, choose the folder you unzipped. The extension replaces its files and restarts by itself. The connection is kept. To find the folder, open the details of OneLink on your browser's extensions page.

- If your browser doesn't let the extension edit the folder, download the new file from Settings → App and extension, copy it over the same folder, and press the reload button on the extensions page.
- From 0.7.0, loading the extension from a different folder replaces the one you have instead of adding another.
- **If you use 0.6.0 or older**, remove the old extension this one time, install the new one, and connect it again with a code.

**Pages you already saved:** click the icon and the extension says **Already in your bookmarks**, with the bookmark's name and category, instead of the add form. If you use the work space, it checks both personal and work. To save the page again, press **Add anyway**. If only `http`/`https` or `www.` differs, the add form tells you there is a similar address. Bookmarks that are only in the hidden category aren't mentioned. (Extension 0.8.0 and later)

Bookmarks you add with the extension appear on an open OneLink page within about 3 seconds. If you were on another tab, OneLink checks as soon as you return to it. A page you haven't used for 10 minutes checks every 10 seconds. To see changes right away, press **Refresh** at the top of a folder window or in the category menu. Changes from other devices appear the same way.

The extension reads the address, title, and icon of the current tab only when you click its icon, and connects only to the OneLink server you entered. Its language follows your browser, not your OneLink account.

## Auto-categorize and AI

When you add a bookmark, OneLink picks a category from where you keep the same site and from the type of site. Nothing is sent outside for this.

For sites it cannot place, it can ask an AI. This is off by default. An administrator picks one and turns it on in Settings → AI connection.

| AI | What you need |
|---|---|
| Claude | An API key from the [Claude Console](https://platform.claude.com) |
| ChatGPT | An API key from [OpenAI](https://platform.openai.com/api-keys) |
| Gemini | An API key from [Google AI Studio](https://aistudio.google.com/apikey) |
| Local LLM | A program with an OpenAI-compatible API, such as Ollama, LM Studio, llama.cpp or vLLM |

- What is sent: the site name (`example.com`), bookmark titles, the site's description, and the names of your own categories. The rest of the address and local network addresses are never sent.
- Claude, ChatGPT and Gemini usage is billed to that account. API usage is separate from subscriptions such as ChatGPT Plus.
- Keys are entered only in Settings and stored encrypted in the database. The secret that decrypts them is kept separately in `./data/secret.key`, so a backup file alone does not reveal them. Anyone with the whole `./data` folder can decrypt them, so do not share the folder.

### Categorizing bookmarks you already have

Open AI categorization from Tools in the top bar or in Settings. AI suggestions may be inaccurate, so check them before you move anything.

1. Choose all bookmarks or one category and click "Start". Sites OneLink knows are placed right away; the AI is asked only about the rest.
2. Check the result, grouped by category. You can leave out or change a whole category or a site, and rename new categories. Expand a site to change a single bookmark.
3. Click "Move". Only the selected bookmarks move. Nothing changes before that.

How bookmarks are categorized:

- **Gathering by address comes first.** If two or more bookmarks share an address, such as `a.example.com` and `b.example.com`, they go to a category named `example.com`. You can change how many are needed, or turn this off. If you rename that category later, new bookmarks from the same address still go there. Naver, Daum, Kakao, Google, Microsoft, Apple and Amazon run different services on each subdomain, so those are handled separately. So are addresses shared by many people, such as `github.io`.
- **Local network addresses go to Servers & NAS.** Every device has its own address, so they are not gathered by address.
- **The remaining sites go to 16 broad categories:** AI, Development, Design, Servers & NAS, News, Shopping, Finance, Government, Videos, Music, Community, Education, Travel, Food & Health, Games and Work tools.
- **Similar categories are gathered into one.** If you have "AI tools" and "AI agents", bookmarks go to the larger one, and you can delete the categories left empty.
- **Your own categories are left alone.** These are the ones that match none of the above, such as "Our family". To sort one of them too, choose it before you start.

When AI is off, only sites OneLink knows are placed.

### Connecting a local LLM

1. Let the LLM program accept connections from other machines. For Ollama, set the environment variable `OLLAMA_HOST=0.0.0.0` and restart it. Do not open this port to the internet.
2. Enter the address in Settings → AI connection → Local LLM.
   - Another machine: `http://192.168.0.10:11434`
   - The same machine as OneLink: `http://host.docker.internal:11434`. Inside the container, `localhost` means OneLink itself. The `docker-compose.yml` from 0.6.0 does not have the required setting, so download it again.
3. Click "Load models", choose a model, and turn it on.

Smaller models pick wrong categories more often. The first request can be slow while the model loads, and OneLink gives up after 60 seconds. Ollama models with `cloud` in their name run on Ollama's servers, not on your machine.

## Reorganizing everything with a file

With many bookmarks, sorting them in a file is faster and more accurate.

1. In Settings → Bookmarks, export your bookmarks. Keep this file: it also lets you go back.
2. Sort the file into folders. You can give it to a capable AI and ask for the same HTML format with folders. Your bookmark addresses and titles are then sent to that AI service.
3. Turn on **Also move bookmarks I already have to match the file** and import the sorted file.

Folders become categories, and the order of categories and bookmarks follows the file. Categories left empty by the move are removed. Titles you edited and favorites stay as they are, and bookmarks missing from the file are not deleted. To go back, import the file from step 1 the same way.

## Troubleshooting

| Problem | What to check |
|---|---|
| Cannot connect | Look at `docker compose ps` and `docker compose logs onelink`. If the port is taken, change `PORT` in `.env` |
| `/data is not writable` or `unable to open database file` in the log | OneLink cannot write to the `data` folder. From 0.7.0 it repairs permissions at startup, so update first. If it still happens, set `PUID` and `PGID` in `.env` to the numbers shown by `id username`, and make sure the disk is not full or read-only |
| Cannot install as an app | Make sure you opened the HTTPS address |
| No status for router or NAS addresses | An administrator needs to turn on Settings → Server → Local network access |
| The extension does not connect | Check the server address and create a new connection code. A code works once, within 10 minutes |
