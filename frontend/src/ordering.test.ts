import { expect, it } from 'vitest';
import { reorder, shift } from './ordering';

const items = [{ id: 1, c: 1 }, { id: 2, c: 1 }, { id: 3, c: 2 }];

it('다른 목록으로 옮긴 항목은 새 목록 순서대로 들어간다', () => {
  const next = reorder(items, [1, 3], (i) => ({ ...i, c: 2 }));
  expect(next.filter((i) => i.c === 2).map((i) => i.id)).toEqual([1, 3]);
  expect(next.filter((i) => i.c === 1).map((i) => i.id)).toEqual([2]);
});

it('위아래로 옮기고, 끝에서는 그대로 둔다', () => {
  expect(shift([1, 2, 3], 2, -1)).toEqual([2, 1, 3]);
  expect(shift([1, 2, 3], 3, 1)).toEqual([1, 2, 3]);
});
