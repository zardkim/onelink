import { describe, expect, it } from 'vitest';
import { firstPlace, fit, ICON, LEAST, moved, spread, stretch } from './places';

const area = { w: 1280, h: 700 };

describe('창의 자리', () => {
  it('화면보다 큰 창은 화면에 맞춘다', () => {
    expect(fit({ x: 0, y: 0, w: 3000, h: 3000 }, area)).toEqual({ x: 0, y: 0, w: 1280, h: 700 });
  });
  it('화면 밖에 있던 창도 잡을 수 있는 만큼은 보인다', () => {
    const box = fit({ x: 2400, y: 1500, w: 700, h: 400 }, area);
    expect(box.x).toBeLessThan(area.w - 100);
    expect(box.y).toBeLessThan(area.h - 40);
    expect(fit({ x: -5000, y: -50, w: 700, h: 400 }, area)).toMatchObject({ x: 120 - 700, y: 0 });
  });
  it('화면이 작아지면 넘치는 창을 안으로 들이고, 일부러 걸쳐 둔 창은 그대로 둔다', () => {
    const box = { x: 700, y: 300, w: 560, h: 380, on: { w: 1280, h: 700 } };
    expect(fit(box, { w: 768, h: 600 })).toEqual({ x: 208, y: 220, w: 560, h: 380 });
    expect(fit(box, area)).toMatchObject({ x: 700, y: 300 });
    expect(fit({ ...box, x: 1000 }, area).x).toBe(1000);
  });
  it('처음 여는 창은 겹치지 않게 비껴 놓고 폴더 쪽을 비운다', () => {
    const [a, b] = [firstPlace(area, 0, 'right'), firstPlace(area, 1, 'right')];
    expect([b.x - a.x, b.y - a.y]).toEqual([32, 32]);
    expect(firstPlace(area, 0, 'left').x).toBeGreaterThan(a.x);
    const small = firstPlace({ w: 768, h: 500 }, 5, 'left');
    expect(small.x + small.w).toBeLessThanOrEqual(768);
  });
  it('왼쪽 위를 끌면 오른쪽 아래 모서리는 그대로 있다', () => {
    const from = { x: 200, y: 100, w: 600, h: 400 };
    expect(stretch(from, 'nw', -50, -30, area)).toEqual({ x: 150, y: 70, w: 650, h: 430 });
    expect(stretch(from, 'nw', 900, 900, area)).toEqual({ x: 800 - LEAST.w, y: 500 - LEAST.h, ...LEAST });
    expect(stretch(from, 'nw', -900, -900, area)).toEqual({ x: 0, y: 0, w: 800, h: 500 });
  });
  it('오른쪽 아래는 화면 끝까지만 커진다', () => {
    expect(stretch({ x: 200, y: 100, w: 600, h: 400 }, 'se', 9000, 9000, area)).toEqual({ x: 200, y: 100, w: 1080, h: 600 });
  });
});

describe('바탕화면의 아이콘', () => {
  const keys = ['a', 'b', 'c', 'd', 'e', 'f', 'g'];
  const at = (placed = {}, on = area, first?: string) => Object.fromEntries(spread(keys, placed, on, first));
  it('끌지 않은 것은 위에서 아래로 채운다', () => {
    expect(at()).toMatchObject({ a: { x: 0, y: 0 }, b: { x: 0, y: 118 }, e: { x: 0, y: 472 }, f: { x: 110, y: 0 } });
  });
  it('끌어 둔 것은 그 자리에 있고 새것은 빈칸으로 간다', () => {
    const now = at({ a: { x: 503, y: 207 }, b: { x: 3, y: 5 } });
    expect(now).toMatchObject({ a: { x: 503, y: 207 }, b: { x: 3, y: 5 }, c: { x: 0, y: 118 } });
  });
  it('화면이 작아지면 모두 화면 안에 겹치지 않게 놓인다', () => {
    const small = { w: 700, h: 400 };
    const now = Object.values(at({ a: { x: 1100, y: 580 }, b: { x: 1000, y: 580 }, c: { x: 1100, y: 460 } }, small));
    for (const s of now) expect(s.x + ICON.w <= small.w && s.y + ICON.h <= small.h).toBe(true);
    for (const [i, s] of now.entries()) for (const o of now.slice(i + 1)) expect(Math.abs(s.x - o.x) >= 84 || Math.abs(s.y - o.y) >= 100).toBe(true);
  });
  it('가장자리에서 비킬 때도 화면 밖으로 나가지 않는다', () => {
    const small = { w: 772, h: 380 };
    const now = Object.values(at(Object.fromEntries(keys.map((k) => [k, { x: 760, y: 260 }])), small));
    for (const s of now) expect(s.x + ICON.w <= small.w && s.y + ICON.h <= small.h).toBe(true);
  });
  it('겹쳐 놓으면 하나가 가까운 빈칸으로 비킨다', () => {
    const now = at({ a: { x: 0, y: 0 }, b: { x: 10, y: 10 } }, area, 'b');
    expect(now.b).toEqual({ x: 10, y: 10 });
    expect(now.a).not.toEqual({ x: 0, y: 0 });
  });
  it('넘칠 만큼 많으면 옆으로 이어진다', () => {
    const many = Array.from({ length: 100 }, (_, i) => String(i));
    expect(new Set([...spread(many, {}, area).values()].map((s) => `${s.x},${s.y}`)).size).toBe(100);
  });
});

describe('어느 PC에서나 같은 배치', () => {
  const placed = { a: { x: 0, y: 0 }, b: { x: 1700, y: 0 }, c: { x: 1590, y: 0 }, d: { x: 220, y: 236 } };
  const keys = Object.keys(placed);
  it('작은 화면에서도 들어가는 것은 똑같이 놓이고, 나간 것은 순서를 지킨다', () => {
    const now = Object.fromEntries(spread(keys, placed, area));
    expect(now).toMatchObject({ a: placed.a, d: placed.d });
    expect(now.b!.x).toBe(area.w - ICON.w);
    expect(now.c!.x).toBeLessThan(now.b!.x);
    expect(Object.fromEntries(spread(keys, placed, { w: 1920, h: 900 }))).toEqual(placed);
  });
  it('작은 화면에서 하나를 옮겨도 나머지의 자리는 바뀌지 않는다', () => {
    expect(moved(keys, placed, area, 'a', { x: 330, y: 0 })).toEqual({ a: { x: 330, y: 0 } });
  });
  it('처음 옮길 때는 모두 지금 자리에 굳힌다', () => {
    expect(moved(['a', 'b', 'c'], {}, area, 'b', { x: 400, y: 300 })).toEqual({ a: { x: 0, y: 0 }, b: { x: 400, y: 300 }, c: { x: 0, y: 236 } });
  });
  it('겹쳐 놓으면 밀려난 것도 기억한다', () => {
    const now = moved(keys, placed, area, 'd', { x: 5, y: 5 });
    expect(Object.keys(now).sort()).toEqual(['a', 'd']);
    expect(now.d).toEqual({ x: 5, y: 5 });
  });
});
