import { describe, expect, it } from 'vitest';
import { firstPlace, fit, LEAST, stretch } from './places';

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
