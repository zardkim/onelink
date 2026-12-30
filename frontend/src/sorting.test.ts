import { describe, expect, it } from 'vitest';
import type { Category } from './api';
import { sortFolders } from './sorting';
import type { Bookmark, Sort } from './api';
import { fillIn, sorted } from './sorting';

const rows = [[1, '나무', 0], [2, 'apple', 3], [3, '가방 10', 1], [4, '가방 2', 1]].map(([id, title, visits]) => ({ id, title, visits }) as Bookmark);
const order = (sort?: Sort, down?: boolean) => sorted(rows, sort, down, 'ko').map((b) => b.id);

it('카테고리를 정렬한다', () => {
  expect(order('manual')).toEqual([1, 2, 3, 4]);
  expect(order()).toEqual([1, 2, 3, 4]); // 예전에 저장해 둔 목록에는 값이 없다
  expect(order('name').filter((id) => id !== 2)).toEqual([4, 3, 1]);
  expect(order('newest')).toEqual([4, 3, 2, 1]);
  expect(order('visits')).toEqual([2, 4, 3, 1]);
  expect(order('name', true)).toEqual([...order('name')].reverse());
  expect(order('newest', false)).toEqual([1, 2, 3, 4]);
  expect(order('visits', false)).toEqual([1, 4, 3, 2]);
});
it('따로 모은 항목의 자리를 지킨다', () => {
  expect(fillIn([3, 1], [1, 2, 3])).toEqual([3, 2, 1]);
  expect(fillIn([9, 1], [1, 2, 3])).toEqual([9, 2, 3, 1]);
  expect(fillIn([], [5])).toEqual([5]);
});

describe('폴더 정렬', () => {
  const rows = [[3, '나무', 1], [1, '가방', 5], [2, 'apple', 5], [4, '가', 9]].map(([id, name, count]) => ({ id, name, count, hidden: id === 4 }) as unknown as Category & { count: number });
  const by = (...[how, down]: [Parameters<typeof sortFolders>[1], boolean]) => sortFolders(rows, how, down, (c) => (c as (typeof rows)[number]).count, 'ko');
  it('이름, 추가일, 북마크 수로 세우고 히든은 맨 뒤에 둔다', () => {
    expect(by('name', false)).toEqual([1, 3, 2, 4]);
    expect(by('name', true)).toEqual([2, 3, 1, 4]);
    expect(by('added', true)).toEqual([3, 2, 1, 4]);
    expect(by('count', true)).toEqual([1, 2, 3, 4]);
  });
});
