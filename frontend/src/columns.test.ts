import { expect, it } from 'vitest';
import { fitting, inColumns } from './columns';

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
