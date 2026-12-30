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
  for (const one of APPS) {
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
  return APPS.find((app) => app.names.some((name) => parts.includes(plain(name))));
}
/** 치는 말이 들어간 앱. 이름이 그 말로 시작하는 것을 앞에 둔다. */
export function searchApps(text: string): PhoneApp[] {
  const first = (app: PhoneApp) => app.names.some((name) => plain(name).startsWith(plain(text)));
  return text.trim() ? APPS.filter((app) => app.names.some((name) => found(name, text))).sort((a, b) => Number(first(b)) - Number(first(a))) : [];
}
/** 앱 주소가 목록의 어느 앱인지 */
export function appOf(url: string): PhoneApp | undefined {
  const scheme = url.split(':')[0]!.toLowerCase();
  return APPS.find((app) => app.url === url) ?? APPS.find((app) => app.url.split(':')[0]!.toLowerCase() === scheme);
}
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
export function openApp(url: string, web = '') {
  watchLeaving();
  away();
  location.href = url;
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
