import { expect, it } from 'vitest';
import { fitting, imageUrl, LIBRARY } from './folderIcons';

it('모든 그림에 이름이 있고 겹치지 않는다', () => {
  expect(LIBRARY.every((one) => one.picture && one.ko && one.en && /^[a-z0-9-]{1,32}$/.test(one.key))).toBe(true);
  expect(new Set(LIBRARY.map((one) => one.ko)).size).toBe(LIBRARY.length);
});
it.each([['개발', 'code'], ['영화·드라마', 'movie'], ['쇼핑몰', 'bag'], ['NAS', 'nas'], ['AI 도구', 'bot'], ['우리집', 'house'], ['Development', 'code'], ['주식/투자', 'chart']])('%s에 어울리는 그림', (name, key) => expect(fitting(name).map((one) => one.key)).toContain(key));
it('어울리는 것이 없으면 비운다', () => {
  expect(fitting('zzz')).toEqual([]);
  expect(fitting('')).toEqual([]);
});
it('올린 그림의 주소', () => {
  expect(imageUrl('img:ab')).toBe('/api/v1/favicons/custom/ab.png');
  expect(imageUrl('code')).toBe('');
});
