import { expect, it } from 'vitest';
import { found } from './hangul';

it('한글을 치는 도중에도 끊기지 않고 찾는다', () => {
  for (const q of ['ㄱ', '개', '갭', '개바', '개발', '']) expect(found('개발', q), q).toBe(true);
  for (const q of ['갑', '값', '갑시', '갑시다']) expect(found('갑시다', q), q).toBe(true);
});
it('첫소리와 영문 대소문자로 찾는다', () => {
  expect(found('우리 집 서버', 'ㅅㅂ')).toBe(true);
  expect(found('GitHub.com', 'hub')).toBe(true);
  expect(found('개발', 'ㅅㅂ')).toBe(false);
  expect(found('개발', '쇼핑')).toBe(false);
});
