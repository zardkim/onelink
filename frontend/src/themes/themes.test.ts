import { describe, expect, it } from 'vitest';
import type { Theme } from './types';

const themes = Object.values(
  import.meta.glob<Theme>(['./*.ts', '!./index.ts', '!./types.ts', '!./*.test.ts'], { eager: true, import: 'default' }),
);

function luminance(hex: string) {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!;
}

function contrast(a: string, b: string) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi! + 0.05) / (lo! + 0.05);
}

describe.each(themes)('$id 테마', ({ id, colors: c }) => {
  it('아이디 형식이 서버 규칙과 맞는다', () => expect(id).toMatch(/^[a-z0-9-]{1,32}$/));
  it.each([
    ['ink', 'bg'], ['ink', 'soft'], ['muted', 'bg'], ['muted', 'soft'], ['on', 'accent'], ['accent', 'bg'], ['bad', 'bg'], ['warn', 'bg'],
  ] as const)('%s 글자가 %s 위에서 읽힌다 (4.5:1 이상)', (fg, bg) => {
    expect(contrast(c[fg], c[bg])).toBeGreaterThanOrEqual(4.5);
  });
});
