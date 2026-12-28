import { expect, test, vi } from 'vitest';

vi.stubGlobal('navigator', { userAgent: '', maxTouchPoints: 0 });
const { knownApp } = await import('./appLink');

test.each([
  ['https://www.youtube.com/', 'youtube://'],
  ['https://www.youtube.com/watch?v=abc&t=3', 'youtube://www.youtube.com/watch?v=abc&t=3'],
  ['m.youtube.com/@name', 'youtube://m.youtube.com/@name'],
  ['https://map.naver.com/p/', 'nmap://'],
  ['https://www.naver.com', 'naversearchapp://'],
  ['https://blog.naver.com/a', ''],
  ['https://x.com/a', 'twitter://'],
  ['https://netflix.com.example.org/', ''],
  ['https://notyoutube.com/', ''],
  ['', ''],
])('%s', (url, app) => expect(knownApp(url)).toBe(app));
