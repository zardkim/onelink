import { describe, expect, it } from 'vitest';
import { fill, type Language } from './text';

const files = import.meta.glob<Language>(['./*.ts', '!./index.ts', '!./text.ts', '!./*.test.ts'], { eager: true, import: 'default' });
const sources = import.meta.glob<string>(['../**/*.{ts,vue}', '!../**/*.test.ts', '!../i18n/*.ts'], { eager: true, query: '?raw', import: 'default' });
const KOREAN = /[가-힣]/;
const bare = (code: string) => code.replace(/\/\*[\s\S]*?\*\/|<!--[\s\S]*?-->/g, '').replace(/(^|\s)\/\/.*/g, '');

const texts = new Set<string>();
for (const code of Object.values(sources)) for (const [, text] of bare(code).matchAll(/'([^'\n]*)'/g)) if (KOREAN.test(text!)) texts.add(text!);
const names = (text: string) => [...new Set([...text.matchAll(/\{(\w+)/g)].map((m) => m[1]))].sort();

it('화면의 모든 한국어가 따옴표 안의 번역할 문장이다', () => {
  for (const [path, code] of Object.entries(sources)) expect(bare(code).replace(/'[^'\n]*'/g, ''), path).not.toMatch(KOREAN);
  expect(texts.size).toBeGreaterThan(200);
});

describe.each(Object.entries(files))('%s', (_, { messages }) => {
  it('빠진 문장도 남는 문장도 없다', () => expect(Object.keys(messages).sort()).toEqual([...texts].sort()));
  it('끼워 넣는 값이 같고 한국어가 남지 않았다', () => {
    for (const [from, to] of Object.entries(messages)) {
      expect(names(to), from).toEqual(names(from));
      expect(to).not.toMatch(KOREAN);
    }
  });
});

it('값과 단수·복수를 채운다', () => {
  expect(fill('{n} {n|site|sites}', { n: 1 })).toBe('1 site');
  expect(fill('{n} {n|site|sites}', { n: 0 })).toBe('0 sites');
  expect(fill('‘{name}’ 삭제', { name: '$& {x}' })).toBe('‘$& {x}’ 삭제');
});
