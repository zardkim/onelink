import type { Bookmark, Plan, Placed, SiteGroup } from './api';

/** 카테고리 번호, 새로 만들 카테고리의 처음 이름, 정하지 못했으면 null */
export type Place = number | string | null;
export interface Row { key: number; site: string; bookmarks: Bookmark[]; to: Place; on: boolean; bySite: boolean }

export const placeOf = ({ category_id, new_name }: Placed): Place => category_id ?? new_name;

/** 이미 그 카테고리에 있는 북마크는 뺀다. 정하지 못한 것은 정리하지 않은 북마크이므로 모두 보여 준다. */
export function rowOf(key: number, group: SiteGroup, to: Place, byId: Map<number, Bookmark>): Row | null {
  const bookmarks = group.ids.map((id) => byId.get(id)).filter((b): b is Bookmark => !!b && b.category_id !== to);
  if (group.by_site) bookmarks.sort((a, b) => a.url.localeCompare(b.url));
  return bookmarks.length ? { key, site: group.site, bookmarks, to, on: to !== null, bySite: group.by_site } : null;
}

export interface Card { to: Place; rows: Row[]; count: number; bySite: boolean }

/** 옮길 곳마다 한 장. 주소로 모은 것이 먼저, 그다음 많은 것부터, 정하지 못한 것은 맨 뒤에 둔다. */
export function cards(rows: Row[]): Card[] {
  const found = new Map<Place, Card>();
  for (const row of rows) {
    const card = found.get(row.to) ?? { to: row.to, rows: [], count: 0, bySite: false };
    card.rows.push(row);
    card.bySite ||= row.bySite;
    card.count += row.bookmarks.length;
    found.set(row.to, card);
  }
  return [...found.values()].sort((a, b) => Number(a.to === null) - Number(b.to === null) || Number(b.bySite) - Number(a.bySite) || b.count - a.count);
}

/** 고른 것을 옮기고 나면 비게 되는 카테고리 */
export function emptied(rows: Row[], bookmarks: Bookmark[]): number[] {
  const left = new Map<number, number>();
  for (const b of bookmarks) left.set(b.category_id, (left.get(b.category_id) ?? 0) + 1);
  const before = [...left.keys()];
  for (const r of rows) {
    if (!r.on || r.to === null) continue;
    for (const b of r.bookmarks) left.set(b.category_id, left.get(b.category_id)! - 1);
    if (typeof r.to === 'number') left.set(r.to, (left.get(r.to) ?? 0) + r.bookmarks.length);
  }
  return before.filter((id) => !left.get(id));
}

/** AI에게 물을 묶음을 한 번에 보낼 만큼씩 나눈다. */
export function batches(plan: Plan, size: number): SiteGroup[][] {
  const ask = plan.groups.filter((g) => g.ask);
  return Array.from({ length: Math.ceil(ask.length / size) }, (_, n) => ask.slice(n * size, (n + 1) * size));
}
