import type { Bookmark, Category, Sort } from './api';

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

export type FolderSort = 'name' | 'added' | 'count';
/** 바탕화면의 폴더를 줄 세운 순서. 히든 카테고리는 언제나 맨 뒤에 둔다. */
export function sortFolders(rows: Category[], by: FolderSort, descending: boolean, count: (c: Category) => number, language: string): number[] {
  const names = new Intl.Collator(language, { numeric: true, sensitivity: 'base' });
  const byName = (a: Category, b: Category) => names.compare(a.name, b.name) || a.id - b.id;
  const compare = { name: byName, added: (a: Category, b: Category) => a.id - b.id, count: (a: Category, b: Category) => count(a) - count(b) }[by];
  return [...rows].sort((a, b) => Number(a.hidden) - Number(b.hidden) || (descending ? -1 : 1) * compare(a, b) || byName(a, b)).map((c) => c.id);
}
