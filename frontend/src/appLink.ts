/** 앱을 여는 주소를 아는 사이트. 앱이 바꿀 수 있어 그대로 저장하지 않고 입력칸에 넣어 주기만 한다. */
const APPS: [RegExp, string][] = [
  [/(^|\.)youtube\.com$/, 'youtube://'],
  [/^map\.naver\.com$/, 'nmap://'],
  [/^(www|m)\.naver\.com$/, 'naversearchapp://'],
  [/^map\.kakao\.com$/, 'kakaomap://'],
  [/(^|\.)coupang\.com$/, 'coupang://'],
  [/(^|\.)instagram\.com$/, 'instagram://'],
  [/(^|\.)facebook\.com$/, 'fb://'],
  [/(^|\.)(twitter|x)\.com$/, 'twitter://'],
  [/(^|\.)netflix\.com$/, 'nflx://'],
  [/(^|\.)spotify\.com$/, 'spotify://'],
  [/(^|\.)discord\.com$/, 'discord://'],
  [/^(web\.)?telegram\.org$/, 'tg://'],
];

export function knownApp(url: string): string {
  let to: URL;
  try {
    to = new URL(/^https?:\/\//i.test(url) ? url : `https://${url}`);
  } catch {
    return '';
  }
  const app = APPS.find(([host]) => host.test(to.hostname))?.[1] ?? '';
  // 유튜브는 뒤에 웹 주소를 붙이면 그 영상이나 채널이 열린다.
  return app === 'youtube://' && to.pathname !== '/' ? `${app}${to.host}${to.pathname}${to.search}` : app;
}

const apple = /iPhone|iPad|iPod/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);

/** 앱이 있는지는 알 수 없다. 없으면 휴대폰이 열 수 없다고 알린다. 누른 순간에 바로 불러야 한다. */
export const openApp = (url: string) => void (location.href = url);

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
