import { describe, expect, it } from 'vitest';
import * as web from './hangul';

// 확장에 넣은 사본도 같은 시험을 거친다.
const extension = import.meta.glob<typeof web>('../../extension/hangul.js', { eager: true })['../../extension/hangul.js']!;

describe.each([['화면', web], ['확장', extension]])('%s', (_, { found }) => {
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
});
