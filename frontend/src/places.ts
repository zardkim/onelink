/** 창의 자리와 크기 계산. 화면이 작아지면 보이는 자리만 옮기고 기억한 값은 그대로 둔다. */
export interface Area { w: number; h: number }
/** on은 그 자리에 놓을 때의 화면 크기 */
export interface Box { x: number; y: number; w: number; h: number; on?: Area }

export const LEAST = { w: 380, h: 240 };
/** 끌어다 놓아도 다시 잡을 수 있게 남겨 두는 너비와 높이 */
const GRIP = { w: 120, h: 44 };
const between = (least: number, value: number, most: number) => Math.max(least, Math.min(value, most));

export function fit(box: Box, area: Area): Box {
  const w = Math.min(Math.max(box.w, LEAST.w), area.w);
  const h = Math.min(Math.max(box.h, LEAST.h), area.h);
  // 직접 화면 밖으로 끌어 둔 창은 두고, 화면이 그때보다 작아져서 넘치는 창은 안으로 들인다.
  const x = box.on && area.w < box.on.w ? between(0, box.x, area.w - w) : between(GRIP.w - w, box.x, area.w - GRIP.w);
  const y = box.on && area.h < box.on.h ? between(0, box.y, area.h - h) : between(0, box.y, area.h - GRIP.h);
  return { x: Math.round(x), y: Math.round(y), w: Math.round(w), h: Math.round(h) };
}

/** 처음 여는 창의 자리. 폴더가 놓인 쪽을 조금 비우고, 여러 개를 열면 조금씩 비껴 놓는다. */
export function firstPlace(area: Area, nth: number, icons: 'left' | 'right', big = false): Box {
  const w = Math.min(big ? 1180 : 720, area.w - 32);
  const h = Math.min(big ? 1400 : 480, area.h - (big ? 24 : 40));
  const step = big ? 0 : (nth % 6) * 32;
  const x = (area.w - w) / 2 + (big ? 0 : icons === 'left' ? 110 : -110) + step;
  return fit({ x: between(8, x, Math.max(8, area.w - w - 8)), y: (big ? 12 : 20) + step, w, h }, area);
}

/** 모서리나 변을 끌어 크기를 바꾼다. edge는 n, s, e, w를 이은 글자다. */
export function stretch(from: Box, edge: string, dx: number, dy: number, area: Area): Box {
  const box = { ...from };
  if (edge.includes('e')) box.w = between(LEAST.w, from.w + dx, area.w - from.x);
  if (edge.includes('s')) box.h = between(LEAST.h, from.h + dy, area.h - from.y);
  if (edge.includes('w')) {
    box.w = between(LEAST.w, from.w - dx, from.x + from.w);
    box.x = from.x + from.w - box.w;
  }
  if (edge.includes('n')) {
    box.h = between(LEAST.h, from.h - dy, from.y + from.h);
    box.y = from.y + from.h - box.h;
  }
  return box;
}

/** 바탕화면의 아이콘 한 칸과, 저절로 놓을 때의 간격 */
export const ICON = { w: 104, h: 114 };
const CELL = { w: 110, h: 118 };
/** 바탕화면에서의 자리. x는 폴더가 시작하는 변(맥은 오른쪽, 윈도우 11은 왼쪽)에서 잰 거리 */
export interface Spot { x: number; y: number }
/** 두 아이콘이 이만큼 가까우면 겹친 것으로 본다. 이름 옆의 빈틈끼리 닿는 것은 둔다. */
const clash = (a: Spot, b: Spot) => Math.abs(a.x - b.x) < 84 && Math.abs(a.y - b.y) < 100;

/**
 * 아이콘을 놓을 자리. 끌어 둔 것(placed)은 그 자리에, 나머지는 위에서 아래로 빈칸을 채운다.
 * 화면이 작아 밖으로 나가는 것은 안으로 들이고, 그래서 겹치면 가까운 빈칸으로 옮긴다. 화면에 맞는 것은 그대로 있도록 먼저 놓고,
 * 나간 것은 먼 것부터 놓아 늘어선 순서를 지킨다. 먼저 줄 것(first)은 겹쳐도 제자리에 둔다.
 */
export function spread(keys: string[], placed: Record<string, Spot>, area: Area, first?: string): Map<string, Spot> {
  const down = Math.max(1, Math.floor((area.h + CELL.h - ICON.h) / CELL.h));
  // 저절로 놓아도 화면을 넘칠 만큼 많으면 옆으로 밀어서 보므로 그 너비까지는 둔다.
  const wide = Math.max(area.w, Math.ceil(keys.length / down) * CELL.w);
  const inside = ({ x, y }: Spot) => ({ x: between(0, x, Math.max(0, wide - ICON.w)), y: between(0, y, Math.max(0, area.h - ICON.h)) });
  const spots = new Map<string, Spot>();
  const free = (spot: Spot) => ![...spots.values()].some((other) => clash(spot, other));
  const cell = (n: number): Spot => ({ x: Math.floor(n / down) * CELL.w, y: (n % down) * CELL.h });
  const cells = Array.from({ length: (Math.ceil(wide / CELL.w) + keys.length) * down }, (_, n) => cell(n));
  // 화면 안에 빈칸이 없을 때만 밖의 칸을 쓴다.
  const open = () => {
    const all = cells.filter(free);
    const seen = all.filter((c) => c.x <= wide - ICON.w);
    return seen.length ? seen : all;
  };
  const out = (k: string) => Number(inside(placed[k]!).x !== placed[k]!.x || inside(placed[k]!).y !== placed[k]!.y);
  const mine = keys.filter((k) => placed[k]).sort((a, b) => Number(b === first) - Number(a === first) || out(a) - out(b) || (out(a) ? placed[b]!.x - placed[a]!.x || placed[b]!.y - placed[a]!.y : 0));
  for (const key of mine) {
    const want = inside(placed[key]!);
    const far = (s: Spot) => Math.hypot(s.x - want.x, s.y - want.y);
    spots.set(key, free(want) ? want : open().reduce((a, b) => (far(b) < far(a) ? b : a)));
  }
  for (const key of keys) if (!spots.has(key)) spots.set(key, open()[0]!);
  return spots;
}

/**
 * 아이콘 하나를 옮겼을 때 새로 기억할 자리. 처음 옮길 때는 나머지도 지금 자리에 굳혀, 빈자리를 메우며 움직이지 않게 한다.
 * 작은 화면이라 안으로 들여 보여 준 것은 기억한 자리를 그대로 두어, 큰 화면의 배치가 흐트러지지 않게 한다.
 */
export function moved(keys: string[], placed: Record<string, Spot>, area: Area, key: string, to: Spot): Record<string, Spot> {
  const before = Object.fromEntries(spread(keys, placed, area));
  const target = spread([key], { [key]: to }, { w: Math.max(area.w, Math.max(...Object.values(before).map((s) => s.x)) + ICON.w), h: area.h }).get(key)!;
  const after = spread(keys, { ...before, [key]: target }, area, key);
  return Object.fromEntries([...after].filter(([k, s]) => k === key || !placed[k] || s.x !== before[k]!.x || s.y !== before[k]!.y));
}
