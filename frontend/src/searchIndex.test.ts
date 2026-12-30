import { describe, expect, it, vi } from 'vitest';
import type { Bookmark } from './api';

vi.mock('./i18n', () => ({ locale: { value: 'ko' } }));
vi.stubGlobal('navigator', { userAgent: '', maxTouchPoints: 0 });
const { entry, search, tagsOf } = await import('./searchIndex');

const site = (title: string, url: string, tags: string[] = []) => ({ title, url, tags }) as Bookmark;
const all = [
  [site('구글', 'https://www.google.co.kr/'), '포털'], [site('네이버 지도', 'https://map.naver.com/'), '지도'], [site('우리집 영화관', 'http://plex.home.lan:32400/', ['영화', '가족 모임']), '집'],
  [site('Plex', 'https://app.plex.tv/'), '집'], [site('온라인 강의', 'https://class.example/'), '공부'], [site('GitHub', 'https://github.com/'), '개발'], [site('내 저장소', 'http://192.168.0.9:3000/', ['Gitea']), '개발'],
] as const;
const entries = all.map(([b, c]) => entry(b, c));
const names = (q: string) => search(entries, q).map((b) => b.title);

describe('검색 색인', () => {
  it.each([['google', '구글'], ['구글', '구글'], ['naver', '네이버 지도'], ['네이버', '네이버 지도'], ['플렉스', 'Plex'], ['깃허브', 'GitHub'], ['깃헙', 'GitHub'], ['없는말', ''], ['기티', '내 저장소'], ['ㄱㄱ', '구글'], ['네이버지도', '네이버 지도'], ['naver map', '네이버 지도']])('%s', (q, title) => {
    if (title) expect(names(q)).toContain(title);
    else expect(names(q)).toEqual([]);
  });
  it('주소의 이름으로도 찾는다', () => expect(names('플렉스').sort()).toEqual(['Plex', '우리집 영화관'].sort()));
  it('이름이 맞는 것이 먼저 나온다', () => expect(names('plex')[0]).toBe('Plex'));
  it('다른 낱말의 일부는 같은 이름으로 보지 않는다', () => expect(names('line')).toEqual([]));
  it('태그로 찾는다', () => {
    expect(names('영화')[0]).toBe('우리집 영화관');
    expect(names('#영화')).toEqual(['우리집 영화관']);
    expect(names('#가족_모임')).toEqual(['우리집 영화관']);
    expect(names('#gitea')).toEqual(['내 저장소']);
    expect(names('#구글')).toEqual([]);
    expect(names('#').length).toBe(2);
  });
  it('카테고리 이름은 맨 뒤', () => expect(names('개발')).toEqual(['GitHub', '내 저장소']));
  it('낱말이 모두 맞아야 한다', () => expect(names('plex 구글')).toEqual([]));
  it('다른 이름을 알려 준다', () => expect(entry(site('구글', 'https://www.google.com/')).names).toContain('Google'));
  it('많이 쓴 태그가 앞', () => expect(tagsOf([site('', '', ['b', 'a']), site('', '', ['b'])])).toEqual(['b', 'a']));
  it('북마크가 많아도 빠르다', () => {
    const many = Array.from({ length: 3000 }, (_, i) => site(`구글 문서 ${i} 네이버 카페`, `https://s${i}.google.com/a/b`, ['일']));
    const start = performance.now();
    const index = many.map((b) => entry(b, '업무'));
    const built = performance.now();
    expect(search(index, 'google')).toHaveLength(3000);
    console.log(`index ${Math.round(built - start)}ms, search ${Math.round(performance.now() - built)}ms`);
    expect(performance.now() - start).toBeLessThan(2000);
  });
});
