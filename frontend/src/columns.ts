/** 카드를 왼쪽부터 차례로, 가장 짧은 칸에 넣는다. 앞 카드의 자리는 뒤 카드가 바뀌어도 그대로다. */
export function inColumns<T>(cards: T[], count: number, height: (card: T) => number): T[][] {
  const columns = Array.from({ length: Math.max(1, count) }, () => ({ cards: [] as T[], tall: 0 }));
  for (const card of cards) {
    const to = columns.reduce((a, b) => (b.tall < a.tall ? b : a));
    to.cards.push(card);
    to.tall += height(card);
  }
  return columns.map((c) => c.cards);
}

/**
 * 카드 하나를 끌어다 놓은 뒤의 순서. 카드는 순서대로 짧은 칸에 들어가므로, 놓은 자리에 가장 가깝게
 * 나오면서 다른 카드가 가장 적게 움직이는 순서를 고른다.
 */
export function dropped<T>(cards: T[], moving: T, column: number, index: number, count: number, height: (card: T) => number): T[] {
  const spot = (order: T[]) => new Map(inColumns(order, count, height).flatMap((c, at) => c.map((card, n) => [card, [at, n] as const] as const)));
  const before = spot(cards);
  const rest = cards.filter((c) => c !== moving);
  let best = cards;
  let least = Infinity;
  for (let at = 0; at <= rest.length; at++) {
    const order = [...rest.slice(0, at), moving, ...rest.slice(at)];
    const now = spot(order);
    const [col, n] = now.get(moving)!;
    const moved = rest.filter((c) => now.get(c)![0] !== before.get(c)![0]).length;
    const cost = (col === column ? 0 : 1e6) + Math.abs(n - index) * 1e3 + moved;
    if (cost < least) [best, least] = [order, cost];
  }
  return best;
}

const NARROWEST = 200;
const GAP = 16;
/** 원하는 칸 수. 한 칸이 너무 좁아지면 줄인다. */
export const fitting = (wanted: number, width: number) => Math.max(1, Math.min(wanted, Math.floor((width + GAP) / (NARROWEST + GAP))));
