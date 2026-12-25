/** 화면에서 끌어 놓은 결과를 목록에 먼저 반영한다. ids는 도착한 목록의 새 순서다. */
export function reorder<T extends { id: number }>(all: T[], ids: number[], update: (item: T) => T): T[] {
  const byId = new Map(all.map((item) => [item.id, item]));
  const moved = ids.map((id) => byId.get(id)).filter((item) => item !== undefined).map(update);
  const taken = new Set(ids);
  return [...all.filter((item) => !taken.has(item.id)), ...moved];
}

export function shift(ids: number[], id: number, by: -1 | 1): number[] {
  const from = ids.indexOf(id);
  const to = from + by;
  if (from < 0 || to < 0 || to >= ids.length) return ids;
  const next = [...ids];
  [next[from], next[to]] = [next[to]!, next[from]!];
  return next;
}
