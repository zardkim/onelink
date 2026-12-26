import type { Bookmark, Sort } from './api';

/** 예전에 저장해 둔 목록에는 방향이 없다. 그때는 이름만 오름차순이었다. */
export const falls = (sort: Sort | undefined, descending: boolean | undefined) => descending ?? (sort === 'newest' || sort === 'visits');

/** 카테고리 안의 순서. manual이면 서버가 준 순서(직접 정한 순서) 그대로다. */
export function sorted(rows: Bookmark[], sort: Sort | undefined, descending: boolean | undefined, language: string): Bookmark[] {
  if (!sort || sort === 'manual') return rows;
  const names = new Intl.Collator(language, { numeric: true, sensitivity: 'base' });
  const byName = (a: Bookmark, b: Bookmark) => names.compare(a.title, b.title) || a.id - b.id;
  const by = { name: byName, newest: (a: Bookmark, b: Bookmark) => a.id - b.id, visits: (a: Bookmark, b: Bookmark) => a.visits - b.visits }[sort];
  const way = falls(sort, descending) ? -1 : 1;
  return [...rows].sort((a, b) => way * by(a, b) || byName(a, b));
}

/** 화면이 따로 모아 보여 준 항목이 빠진 순서에, 그 항목을 원래 있던 자리에 도로 넣는다. */
export function fillIn(ids: number[], before: number[]): number[] {
  const full = [...ids];
  before.forEach((id, at) => full.includes(id) || full.splice(Math.min(at, full.length), 0, id));
  return full;
}
