import { computed, reactive } from 'vue';
import type { Me } from './api';
import { prefs } from './board';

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

/** 넓은 화면(desk)은 메뉴 막대·창·Dock, 휴대폰(phone)은 배경과 Dock만 쓴다. 옆으로 눕힌 휴대폰처럼 낮은 화면(low)에는 자리가 없어 위쪽 막대만 둔다. */
export const shape = computed(() => (size.width < 768 ? 'phone' : size.height < 520 ? 'low' : 'desk'));

/** 북마크 화면과 설정, 도구 화면이 함께 쓰는 창. --dock-room은 휴대폰에서 아래에 떠 있는 Dock의 자리다. */
export const frame = computed(() => ({
  low: '',
  phone: `window mx-2 mt-2 mb-(--dock-room) min-h-[70dvh] ${prefs.dock ? '[--dock-room:calc(84px+env(safe-area-inset-bottom))]' : '[--dock-room:calc(52px+env(safe-area-inset-bottom))]'}`,
  desk: `window mx-[clamp(16px,7vw-40px,140px)] mt-3 flex min-h-0 flex-1 flex-col ${prefs.dock ? 'mb-4' : 'mb-1'}`,
}[shape.value]));

/** Dock의 자리. 휴대폰에서는 화면 아래에 떠 있고, 화면보다 길면 안에서 좌우로 민다. */
export const dockAt = computed(() => (shape.value === 'desk' ? 'mb-3 flex-none self-center' : 'fixed bottom-[calc(8px+env(safe-area-inset-bottom))] left-1/2 z-10 w-max max-w-[calc(100%-16px)] -translate-x-1/2'));
