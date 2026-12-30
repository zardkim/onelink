import { expect, test, vi } from 'vitest';

vi.stubGlobal('navigator', { userAgent: '', maxTouchPoints: 0 });
const { appAddress, appOf, isAppUrl, knownApp, searchApps, shortcutName, shortcutUrl } = await import('./appLink');
const { APPS } = await import('./apps');

test.each([
  ['https://www.youtube.com/', '', 'youtube://'],
  ['https://www.youtube.com/watch?v=abc&t=3', '', 'youtube://www.youtube.com/watch?v=abc&t=3'],
  ['m.youtube.com/@name', '', 'youtube://m.youtube.com/@name'],
  ['https://music.youtube.com/a', '', 'vnd.youtube.music://music.youtube.com/'],
  ['https://map.naver.com/p/', '', 'nmap://'],
  ['https://www.naver.com', '', 'naversearchapp://'],
  ['https://m.naver.com', '', 'naversearchapp://'],
  ['https://blog.naver.com/a', '', 'naverblog://'],
  ['https://finance.naver.com/', '', undefined],
  ['https://x.com/a', '', 'twitter://'],
  ['https://netflix.com.example.org/', '', undefined],
  ['https://notyoutube.com/', '', undefined],
  ['https://www.google.com/maps/place/a', '', 'comgooglemaps://'],
  ['https://www.google.com/mapsx', '', 'google://'],
  ['https://docs.google.com/spreadsheets/d/1', '', 'googlesheets://'],
  ['https://discord.com/', '카카오톡', 'discord://'],
  ['https://app.plex.tv/desktop', '', 'plex://'],
  ['https://listen.plex.tv/', '', 'plexamp://'],
  ['https://myhome.iptime.org:5001/', '', undefined],
  // 주소로 못 찾으면 이름으로
  ['http://192.168.0.1/', 'ipTIME', 'itms-apps://apps.apple.com/kr/app/id1115957776'],
  ['http://192.168.0.2:5000/', '시놀로지', 'itms-apps://apps.apple.com/kr/app/id429865523'],
  ['https://a.example/', '카카오톡', 'kakaotalk://'],
  ['https://a.example/', 'KakaoTalk | 카카오 고객센터', 'kakaotalk://'],
  ['https://a.example/', '유튜브 - 모두의 영상', 'youtube://'],
  ['https://a.example/', '카카오톡 이모티콘 만들기', undefined],
  ['https://a.example/', 'X', undefined],
  ['', '', undefined],
])('%s %s', (url, title, app) => {
  const known = knownApp(url, title);
  expect(known && appAddress(known, url)).toBe(app);
});

test('search', () => {
  const names = (text: string) => searchApps(text).map((app) => app.ko);
  expect(names('카카오')).toContain('카카오톡');
  expect(names('ㅋㅋㅇㅌ')).toContain('카카오톡');
  expect(names('국민은행')).toEqual(['KB스타뱅킹']);
  expect(names('toss')[0]).toBe('토스');
  expect(names('없는앱')).toEqual([]);
  expect(names(' ')).toEqual([]);
});

test('shortcuts', () => {
  for (const name of ['DSfinder', 'ipTIME 관리', 'a&b=c']) {
    expect(isAppUrl(shortcutUrl(name))).toBe(true);
    expect(shortcutName(shortcutUrl(name))).toBe(name);
  }
  expect(shortcutUrl('A B')).toBe('shortcuts://run-shortcut?name=A%20B');
  expect(shortcutUrl(' ')).toBe('');
  for (const url of ['shortcuts://', 'youtube://', 'shortcuts://run-shortcut?name=a&input=text', 'shortcuts://run-shortcut?name=%']) expect(shortcutName(url), url).toBe(null);
});

test('the list is usable', () => {
  expect(new Set(APPS.map((app) => app.url)).size).toBe(APPS.length);
  for (const app of APPS) {
    expect(isAppUrl(app.url), app.url).toBe(true);
    expect(appOf(app.url)).toBe(app);
    for (const site of app.sites) if (!site.includes('/')) expect(knownApp(`https://${site.replace('=', '')}/`), site).toBe(app);
  }
  for (const text of ['https://a.example', 'JavaScript:x', '카카오톡', 'youtube', 'a b://']) expect(isAppUrl(text), text).toBe(false);
});
