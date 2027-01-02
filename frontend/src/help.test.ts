import { expect, test } from 'vitest';

type Topic = { id: string; group: string; title: string; text: string; steps?: string[]; notes?: string[]; shot?: string; alt?: string; admin?: boolean };
const files = import.meta.glob<Topic[]>('./help/*.json', { import: 'default', eager: true });
const ko = files['./help/ko.json']!;
const en = files['./help/en.json']!;
const shots = Object.keys(import.meta.glob('../public/shots/*.webp'));

test('두 언어의 도움말은 같은 항목을 같은 순서로 담는다', () => {
  const shape = (all: Topic[]) => all.map((x) => [x.id, x.shot, !!x.admin, all.findIndex((y) => y.group === x.group), x.steps?.length]);
  expect(shape(en)).toEqual(shape(ko));
  expect(new Set(ko.map((x) => x.id)).size).toBe(ko.length);
});

test('그림마다 파일과 설명이 있고, 굵은 글씨의 짝이 맞는다', () => {
  for (const [language, all] of Object.entries({ ko, en })) {
    for (const x of all) {
      if (x.shot) expect([shots.includes(`../public/shots/${x.shot}-${language}.webp`), !!x.alt], `${x.id} ${language}`).toEqual([true, true]);
      for (const line of [x.text, ...(x.steps ?? []), ...(x.notes ?? [])]) expect(line.split('**').length % 2, line).toBe(1);
    }
  }
});
