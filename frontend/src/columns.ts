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

const NARROWEST = 200;
const GAP = 16;
/** 원하는 칸 수. 한 칸이 너무 좁아지면 줄인다. */
export const fitting = (wanted: number, width: number) => Math.max(1, Math.min(wanted, Math.floor((width + GAP) / (NARROWEST + GAP))));
