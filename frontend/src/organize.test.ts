import { expect, test } from 'vitest';
import type { Bookmark, SiteGroup } from './api';
import { batches, cards, emptied, rowOf, type Row } from './organize';

const mark = (id: number, category_id: number) => ({ id, category_id }) as Bookmark;
const group = (site: string, ids: number[], ask = false): SiteGroup => ({ site, ids, ask, by_site: site === 'aa.com', category_id: null, new_name: null });
const byId = new Map([mark(1, 10), mark(2, 20), mark(3, 20)].map((b) => [b.id, b]));

test('이미 그 카테고리에 있는 북마크는 옮기지 않는다', () => {
  expect(rowOf(0, group('a.com', [1, 2, 99]), 10, byId)?.bookmarks.map((b) => b.id)).toEqual([2]);
  expect(rowOf(0, group('a.com', [1]), 10, byId)).toBeNull();
  expect(rowOf(0, group('a.com', [1]), null, byId)?.on).toBe(false);
});

test('옮길 곳마다 묶고 정하지 못한 것은 맨 뒤에 둔다', () => {
  const rows = [rowOf(0, group('a', [1]), null, byId)!, rowOf(1, group('b', [1]), 20, byId)!, rowOf(2, group('c', [2, 3]), 'AI', byId)!];
  expect(cards(rows).map((c) => [c.to, c.count])).toEqual([['AI', 2], [20, 1], [null, 1]]);
  rows.push(rowOf(3, group('aa.com', [1]), 'aa.com', byId)!);
  expect(cards(rows)[0]!.to).toBe('aa.com');
});

test('비게 되는 카테고리', () => {
  const all = [...byId.values()];
  const row = (ids: number[], to: Row['to'], on = true): Row => ({ key: 0, site: 'x', bookmarks: ids.map((i) => byId.get(i)!), to, on, bySite: false });
  expect(emptied([row([1], 20)], all)).toEqual([10]);
  expect(emptied([row([1], 20, false)], all)).toEqual([]);
  expect(emptied([row([1], 20), row([2], 10)], all)).toEqual([]);
  expect(emptied([row([2], 'AI')], all)).toEqual([]);
});

test('AI에게 물을 것만 나눈다', () => {
  const groups = [group('a', [1], true), group('b', [2]), group('c', [3], true), group('d', [4], true)];
  expect(batches({ groups, kept: [], names: [] }, 2).map((b) => b.map((g) => g.site))).toEqual([['a', 'c'], ['d']]);
});
