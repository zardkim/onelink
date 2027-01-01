import { expect, test, vi } from 'vitest';

vi.stubGlobal('navigator', { userAgent: 'Mozilla/5.0 (Linux; Android 16) Chrome/140.0 Mobile', maxTouchPoints: 5 });
const { addressHere, shortcutUrl } = await import('./appLink');

test.each([
  ['termix-mobile://', 'https://ssh.home.example/', 'Termix', 'intent://#Intent;scheme=termix-mobile;package=com.karmaa.termix;end'],
  ['kakaotalk://', 'https://a.example/', '', 'intent://#Intent;scheme=kakaotalk;package=com.kakao.talk;end'],
  // 여는 주소는 소문자로 부른다
  ['YES24://', '', '', 'intent://#Intent;scheme=yes24;package=com.yes24.commerce;end'],
  ['tvingapp://main', '', '', 'intent://main#Intent;scheme=tvingapp;package=net.cj.cjhv.gs.tving;end'],
  // 사이트가 앱을 밝힌 것은 북마크의 웹 주소로
  ['youtube://www.youtube.com/watch?v=abc', 'https://www.youtube.com/watch?v=abc#t', '', 'intent://www.youtube.com/watch?v=abc#Intent;scheme=https;package=com.google.android.youtube;end'],
  ['youtube://', 'http://192.168.0.2/', '', 'intent://www.youtube.com/#Intent;scheme=https;package=com.google.android.youtube;end'],
  ['googlechrome://', 'http://a.example/b', '', 'intent://a.example/b#Intent;scheme=http;package=com.android.chrome;end'],
  // 아이폰에서 앱 스토어를 거치는 앱
  ['itms-apps://apps.apple.com/kr/app/id429865523', '', '', 'market://details?id=com.synology.DSfinder'],
  ['itms-apps://apps.apple.com/kr/app/id1', '', '', ''],
  // 아이폰용 웹 주소는 쓰지 않는다
  ['itms-apps://apps.apple.com/kr/app/id1241040030', '', '', 'market://details?id=com.blizzard.messenger'],
  ['market://details?id=org.example.app', '', '', 'market://details?id=org.example.app'],
  // 단축어는 아이폰에만 있다
  [shortcutUrl('카톡'), 'https://a.example/', '카카오톡', 'intent://#Intent;scheme=kakaotalk;package=com.kakao.talk;end'],
  [shortcutUrl('무엇'), 'https://a.example/', '무엇', ''],
  ['photos-redirect://', '', '', ''],
  ['myapp://go', '', '', 'myapp://go'],
])('%s %s %s', (url, web, title, here) => expect(addressHere(url, web, title)).toBe(here));
