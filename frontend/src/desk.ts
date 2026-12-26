import { reactive } from 'vue';
import type { Me } from './api';

const urls = import.meta.glob<string>('./wallpapers/*.svg', { eager: true, query: '?url', import: 'default' });
/** 화면이 가진 배경. 이름은 설정에서 번역해 보여 준다. */
export const wallpapers = [
  { id: 'hills', name: '산 능선' },
  { id: 'sea', name: '바다' },
  { id: 'night', name: '밤하늘' },
  { id: 'paper', name: '파스텔' },
].map((w) => ({ ...w, url: urls[`./wallpapers/${w.id}.svg`]! }));

export const photoUrl = (me: Me) => (me.photo ? `/api/v1/me/photo/${me.photo}.jpg` : '');

/** 사진을 불러오지 못하면(연결 끊김, 백업에서 되돌린 서버) 아래에 깔아 둔 그림이 보인다. */
export function backdrop(me: Me | null): string {
  const drawn = `url("${(wallpapers.find((w) => w.id === me?.wallpaper) ?? wallpapers[0]!).url}")`;
  return me?.wallpaper === 'photo' && me.photo ? `url("${photoUrl(me)}"), ${drawn}` : drawn;
}

export const size = reactive({ width: innerWidth, height: innerHeight });
addEventListener('resize', () => Object.assign(size, { width: innerWidth, height: innerHeight }));
