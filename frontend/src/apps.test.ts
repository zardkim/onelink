import { afterEach, describe, expect, it, vi } from 'vitest';
import bundled from '../../apps/apps.json';

vi.stubGlobal('navigator', { userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X)', maxTouchPoints: 5, language: 'ko' });
const { APPS, GROUPS, followApps } = await import('./apps');
const { knownApp } = await import('./appLink');
const { Smartphone } = await import('@lucide/vue');
const { entry } = await import('./searchIndex');
import type { Bookmark } from './api';

const answer = (revision: number, apps: string[][]) => vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ revision, updated: '2027-01-01', groups: [{ group: '새것|New', icon: 'later', color: '#112233', apps }] }))));
const site = { title: 'Brandnew', url: 'https://brandnew.example/', tags: [] } as unknown as Bookmark;
afterEach(() => vi.unstubAllGlobals());

describe('앱 목록 바꾸기', () => {
  it('화면에 든 것보다 새것일 때만 묻는다', async () => {
    answer(bundled.revision, []);
    await followApps();
    await followApps(bundled.revision);
    expect(fetch).not.toHaveBeenCalled();
    expect(APPS.value.length).toBeGreaterThan(200);
  });
  it('받지 못하면 쓰던 목록을 둔다', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => { throw new TypeError(); }));
    await followApps(9999);
    expect(APPS.value.length).toBeGreaterThan(200);
  });
  it('새 목록으로 바꾸면 찾기와 색인에도 쓴다', async () => {
    expect(knownApp(site.url)).toBeUndefined();
    answer(9999, [['brandnew://', '새앱|Brandnew', 'brandnew.example', '']]);
    await followApps(9999);
    expect(knownApp(site.url)?.url).toBe('brandnew://');
    expect(entry(site).names).toContain('새앱');
    expect(GROUPS.value[0]!.icon).toBe(Smartphone); // 모르는 아이콘
  });
});
