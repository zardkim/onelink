import { describe, expect, it } from 'vitest';
import { contrast, textOn } from '../color';
import type { Theme } from './types';

const themes = Object.values(
  import.meta.glob<Theme>(['./*.ts', '!./index.ts', '!./types.ts', '!./*.test.ts'], { eager: true, import: 'default' }),
);

describe.each(themes)('$id 테마', ({ id, bar, page, colors: c }) => {
  it('아이디 형식이 서버 규칙과 맞는다', () => expect(id).toMatch(/^[a-z0-9-]{1,32}$/));
  it.each([
    ['ink', 'bg'], ['ink', 'soft'], ['muted', 'bg'], ['muted', 'soft'], ['on', 'accent'], ['accent', 'bg'], ['bad', 'bg'], ['warn', 'bg'],
  ] as const)('%s 글자가 %s 위에서 읽힌다 (4.5:1 이상)', (fg, bg) => {
    expect(contrast(c[fg], c[bg])).toBeGreaterThanOrEqual(4.5);
  });
  it.each(bar)('위쪽 막대 %s 위의 흰 글자가 읽힌다', (color) => expect(contrast('#ffffff', color)).toBeGreaterThanOrEqual(4.5));
  it.each(page)('바탕 %s 위의 글자가 읽힌다', (color) => {
    for (const fg of ['ink', 'muted', 'accent', 'bad', 'warn'] as const) expect(contrast(c[fg], color), fg).toBeGreaterThanOrEqual(4.5);
  });
});

it('카테고리 색 위의 글자가 읽힌다', () => {
  for (const color of ['#2f6fde', '#6d4bd1', '#c2410c', '#ffd400', '#777777', '#000000', '#ffffff']) expect(contrast(textOn(color), color), color).toBeGreaterThanOrEqual(4.5);
});
