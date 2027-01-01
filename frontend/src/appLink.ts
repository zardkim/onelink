import { ref } from 'vue';
import { APPS, type PhoneApp } from './apps';
import { locale } from './i18n';
import { found } from './hangul';

export const appName = (app: PhoneApp) => (locale.value === 'ko' ? app.ko : app.en);
const plain = (text: string) => text.toLowerCase().replace(/\s+/g, '');

export function siteApp(to: URL): PhoneApp | undefined {
  const host = to.hostname.replace(/^(www|m|mobile)\./, '');
  let best = 0;
  let app: PhoneApp | undefined;
  for (const one of APPS.value) {
    for (const site of one.sites) {
      const exact = site.startsWith('=');
      const slash = site.indexOf('/');
      const name = slash < 0 ? site.slice(exact ? 1 : 0) : site.slice(0, slash);
      const fits = (host === name || (!exact && host.endsWith(`.${name}`))) && (slash < 0 || `${to.pathname}/`.startsWith(`${site.slice(slash)}/`));
      if (fits && site.length > best) [best, app] = [site.length, one];
    }
  }
  return app;
}

export function parse(url: string): URL | null {
  try {
    return new URL(/^https?:\/\//i.test(url) ? url : `https://${url}`);
  } catch {
    return null; // 아직 다 쓰지 않은 주소
  }
}
/** 북마크의 주소로, 없으면 이름으로 앱을 찾는다. 앱이 주소를 바꿀 수 있어 권하기만 한다. */
export function knownApp(url: string, title = ''): PhoneApp | undefined {
  const to = parse(url);
  return (to && siteApp(to)) ?? namedApp(title);
}
/** 이 북마크에서 앱을 열 주소. 유튜브는 뒤에 웹 주소를 붙이면 그 영상이나 채널이 열린다. */
export function appAddress(app: PhoneApp, url: string): string {
  const to = parse(url);
  const deep = app.url === 'youtube://' && to && to.pathname !== '/' && /(^|\.)youtube\.com$/.test(to.hostname);
  return deep ? `${app.url}${to.host}${to.pathname}${to.search}` : app.url;
}
/** 이름 전체나 ‘ - ’, ‘ | ’, ‘: ’로 나뉜 한 부분이 앱 이름과 같은 것 */
function namedApp(title: string): PhoneApp | undefined {
  const parts = [title, ...title.split(/\s[-–—|·]\s|[|:(),]/)].map(plain).filter((part) => part.length > 1);
  return APPS.value.find((app) => app.names.some((name) => parts.includes(plain(name))));
}
/** 치는 말이 들어간 앱. 이름이 그 말로 시작하는 것을 앞에 둔다. */
export function searchApps(text: string): PhoneApp[] {
  const first = (app: PhoneApp) => app.names.some((name) => plain(name).startsWith(plain(text)));
  return text.trim() ? APPS.value.filter((app) => app.names.some((name) => found(name, text))).sort((a, b) => Number(first(b)) - Number(first(a))) : [];
}
/** 앱 주소가 목록의 어느 앱인지 */
export function appOf(url: string): PhoneApp | undefined {
  const pack = playPack(url);
  if (pack) return APPS.value.find((app) => app.pack === pack);
  const scheme = url.split(':')[0]!.toLowerCase();
  // 앱 스토어의 주소는 앞부분이 모두 같다.
  return APPS.value.find((app) => app.url === url) ?? (scheme === 'itms-apps' ? undefined : APPS.value.find((app) => app.url.split(':')[0]!.toLowerCase() === scheme));
}
/** Play 스토어의 앱 화면 주소에서 패키지 이름을 읽는다. 스토어에서 공유한 웹 주소도 받는다. */
export const playPack = (url: string) => /^(?:market:\/\/|https:\/\/play\.google\.com\/store\/apps\/)details\?(?:\S*&)?id=([A-Za-z]\w*(?:\.\w+)+)(?:[&#]\S*)?$/.exec(url.trim())?.[1] ?? '';
export const playUrl = (pack: string) => `market://details?id=${pack}`;
/** 여는 주소를 몰라 앱 스토어 화면으로 가는 앱 */
export const viaStore = (url: string) => url.startsWith('itms-apps://apps.apple.com/');
/** 아이폰의 단축어를 실행하는 주소. 여는 주소를 모르는 앱도 '앱 열기' 단축어를 거쳐 연다. */
const RUN = 'shortcuts://run-shortcut?name=';
export const shortcutUrl = (name: string) => (name.trim() ? RUN + encodeURIComponent(name.trim()) : '');
/** 단축어를 실행하는 주소이면 그 이름. 다른 값이 더 붙은 것은 직접 적은 주소로 둔다. */
export function shortcutName(url: string): string | null {
  if (!url.startsWith(RUN) || url.includes('&')) return null;
  try {
    return decodeURIComponent(url.slice(RUN.length));
  } catch {
    return null;
  }
}
export const isAppUrl = (text: string) => /^(?!(https?|wss?|ftp|javascript|vbscript|data|file|filesystem|blob|about|view-source):)[a-z][a-z0-9+.-]*:\S*$/i.test(text.trim());

const apple = /iPhone|iPad|iPod/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);

export const android = /Android/.test(navigator.userAgent);

/** 패키지를 정해 부르는 주소. 앱이 없거나 이 주소를 받지 않으면 크롬이 Play 스토어의 앱 화면을 연다. */
function intent(url: string, pack: string) {
  const [, scheme, rest] = /^([^:]+):([^#]*)/.exec(url)!;
  return `intent:${rest}#Intent;scheme=${scheme!.toLowerCase()};package=${pack};end`;
}
/** 아이폰이 앱으로 넘기는 웹 주소. 앱이 받는 사이트의 북마크이면 그 주소를 쓴다. */
function applePage(app: PhoneApp, web: string): string {
  const to = parse(web);
  const own = to && app.apple.some((page) => page.endsWith('*') && new URL(page).host === to.host);
  return own ? to.href.replace(/^http:/, 'https:') : (app.apple[0] ?? '').replace('*', '');
}
function storeApp(url: string, web: string) {
  const app = viaStore(url) ? appOf(url) : undefined;
  return app ? applePage(app, web) : '';
}
/** 적어 둔 앱 주소를 이 기기에서 여는 주소. 이 기기에서 열 수 없으면 빈 글이고, 그때는 웹으로 연다. */
export function addressHere(url: string, web = '', title = ''): string {
  if (!android) return /^(market|intent):/i.test(url) ? '' : storeApp(url, web) || url;
  const own = shortcutName(url) === null;
  const app = own ? appOf(url) : knownApp(web, title);
  if (app?.page) {
    // 사이트가 따로 없는 앱은 브라우저다.
    const to = parse(web);
    return intent(to && !app.sites.length ? to.href : to && siteApp(to) === app ? to.href.replace(/^http:/, 'https:') : app.page, app.pack);
  }
  // 고른 앱이면 뒤에 적어 둔 것까지 넘긴다.
  if (app?.pack) return viaStore(app.url) || playPack(url) ? playUrl(app.pack) : intent(own ? url : app.url, app.pack);
  return app || !own || viaStore(url) ? '' : url;
}

/** 열리지 않은 것으로 보이는 앱. AppReportDialog가 묻는다. */
export const unopened = ref<{ url: string; web: string } | null>(null);
let waiting = 0;
const away = () => {
  clearTimeout(waiting);
  unopened.value = null;
};
let watching = false;
function watchLeaving() {
  if (watching) return;
  watching = true;
  document.addEventListener('visibilitychange', () => document.visibilityState === 'hidden' && away());
  addEventListener('pagehide', away);
}

/**
 * 앱이 있는지는 알 수 없다. 없으면 휴대폰이 열 수 없다고 알린다. 누른 순간에 바로 불러야 한다.
 * 앱이 열리면 이 화면은 가려진다. 잠시 뒤에도 그대로 보이면 열리지 않은 것으로 보고 물어본다.
 */
export function openApp(url: string, web = '', title = '') {
  watchLeaving();
  away();
  const to = addressHere(url, web, title);
  // 웹 주소는 누름으로 연 새 탭이어야 앱으로 넘어간다. 앱이 없으면 그 탭에 사이트가 나온다.
  if (to.startsWith('https:')) return void window.open(to, '_blank', 'noopener,noreferrer');
  location.href = to;
  // 단축어 앱은 늘 있다. 이름이 틀리면 단축어 앱이 알린다.
  if (!viaStore(url) && shortcutName(url) === null) waiting = window.setTimeout(() => (unopened.value = { url, web }), 2500);
}

/** 알릴 때 쓰는 기기의 종류. 예: iPhone, iOS 18.5 */
export function deviceName(agent = navigator.userAgent): string {
  const ios = /(iPhone|iPad).*? OS (\d+)[_.](\d+)/.exec(agent);
  if (ios) return `${ios[1]}, iOS ${ios[2]}.${ios[3]}`;
  const android = /Android (\d+)/.exec(agent);
  return android ? `Android ${android[1]}` : apple ? 'iPad' : '';
}
/** 알릴 주소. 뒤에는 개인 정보가 있을 수 있어 앞부분만 쓴다. */
export const publicPart = (url: string) => (viaStore(url) ? url.split('?')[0]! : `${url.split(':')[0]!.toLowerCase()}://`);

/**
 * 아이폰은 누름으로 시작한 이동이 설치된 앱의 웹 주소이면 앱으로 넘긴다. 누름으로 연 빈 탭도 그 허용을 물려받아
 * 기다렸다 옮겨도 앱으로 간다. 출처가 다른 틀에는 물려주지 않으므로 그 안에서 탭을 옮긴다(public/web.js).
 */
export function openWeb(url: string, waiting: string) {
  const tab = apple ? window.open('', '_blank') : null;
  if (!tab) return void window.open(url, '_blank', 'noopener,noreferrer');
  tab.opener = null;
  tab.document.body.style.cssText = 'margin:25vh 24px;text-align:center;font:42px sans-serif;color:#667';
  tab.document.body.textContent = waiting;
  const frame = tab.document.createElement('iframe');
  frame.setAttribute('sandbox', 'allow-scripts allow-top-navigation');
  frame.style.display = 'none';
  frame.src = `${location.origin}/web.html#${url}`;
  tab.document.body.append(frame);
}
