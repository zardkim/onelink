import { expect, it } from 'vitest';
import { dropped, fitting, inColumns } from './columns';

it('카드를 짧은 칸부터 채운다', () => {
  expect(inColumns([1, 1, 1, 1], 3, (n) => n)).toEqual([[1, 1], [1], [1]]);
  expect(inColumns([9, 2, 3, 1, 4], 3, (n) => n)).toEqual([[9], [2, 1, 4], [3]]);
  expect(inColumns([1], 3, (n) => n)).toEqual([[1], [], []]);
  expect(inColumns([], 0, () => 1)).toEqual([[]]);
});
it('좁으면 칸을 줄인다', () => {
  expect(fitting(3, 988)).toBe(3);
  expect(fitting(6, 988)).toBe(4);
  expect(fitting(3, 330)).toBe(1);
  expect(fitting(3, 0)).toBe(1);
});
it('끌어다 놓은 자리에 가장 가까운 순서를 고른다', () => {
  const tall: Record<string, number> = { a: 9, b: 3, c: 2, d: 5, e: 4, f: 1 };
  const all = Object.keys(tall);
  const height = (c: string) => tall[c]!;
  expect(inColumns(all, 3, height)).toEqual([['a'], ['b', 'e', 'f'], ['c', 'd']]);
  const drop = (card: string, column: number, index: number) => inColumns(dropped(all, card, column, index, 3, height), 3, height)[column]!.indexOf(card);
  expect(drop('f', 0, 0)).toBe(0);
  expect(drop('e', 0, 0)).toBe(0);
  expect(drop('a', 1, 0)).toBe(0);
  expect(drop('c', 1, 0)).toBe(0);
  expect(dropped(all, 'd', 0, 1, 1, height)).toEqual(['a', 'd', 'b', 'c', 'e', 'f']);
  expect([...dropped(all, 'f', 0, 1, 3, height)].sort()).toEqual(all); // 그 자리가 안 되어도 빠지는 카드는 없다
});
