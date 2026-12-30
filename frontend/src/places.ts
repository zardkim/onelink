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
