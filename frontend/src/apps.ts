import { computed, shallowRef, type Component } from 'vue';
import { BookOpen, Briefcase, Clapperboard, Cloud, CreditCard, Gamepad2, House, MapPin, MessageCircle, Music, Plane, Search, Server, ShoppingBag, Smartphone, Users, Utensils } from '@lucide/vue';
import bundled from '../../apps/apps.json';
import { api } from './api';

/**
 * 휴대폰에서 고를 수 있는 앱. 목록은 앱과 따로 배포한다(저장소의 apps/README.md). 화면에 든 목록으로 시작하고,
 * 서버가 더 새 목록을 받아 두었으면 그것으로 바꾼다.
 */
export interface PhoneApp { url: string; ko: string; en: string; names: string[]; sites: string[]; /** 안드로이드 패키지 이름. 없으면 아이폰에만 있다 */ pack: string; /** 안드로이드에서 앱 주소 대신 쓰는 웹 주소 */ page: string; /** 아이폰에서 앱을 여는 웹 주소. 뒤에 *가 붙으면 그 사이트의 다른 주소도 앱이 연다 */ apple: string[] }
/** icon은 아래 ICONS의 이름, color는 그 바탕색 */
export interface AppGroup { ko: string; en: string; icon: Component; color: string; apps: PhoneApp[] }
const ICONS: Record<string, Component> = { search: Search, chat: MessageCircle, users: Users, video: Clapperboard, music: Music, game: Gamepad2, bag: ShoppingBag, food: Utensils, map: MapPin, plane: Plane, card: CreditCard, work: Briefcase, cloud: Cloud, server: Server, book: BookOpen, home: House, phone: Smartphone };
interface List { revision: number; groups: { group: string; icon: string; color: string; apps: string[][] }[] }
const list = shallowRef<List>(bundled);
export const GROUPS = computed((): AppGroup[] => list.value.groups.map(({ group, icon, color, apps }) => {
  const [groupKo, groupEn] = group.split('|') as [string, string];
  return {
    ko: groupKo,
    en: groupEn,
    icon: ICONS[icon] ?? Smartphone,
    color,
    apps: (apps as [string, string, string?, string?, string?][]).map(([url, name, sites, android = '', apple]) => {
      const [ko, en, ...others] = name.split('|') as [string, string, ...string[]];
      const [pack, page = ''] = android.split(' ') as [string, string?];
      return { url, ko, en, names: [ko, en, ...others], sites: sites ? sites.split(' ') : [], pack, page, apple: apple ? apple.split(' ') : [] };
    }),
  };
}));
export const APPS = computed(() => GROUPS.value.flatMap((group) => group.apps));

let asking = false;
/** 서버의 목록이 더 새것이면 받는다. 번호는 북마크 목록과 함께 온다. */
export async function followApps(revision = 0) {
  if (revision <= list.value.revision || asking) return;
  asking = true;
  try {
    const now = await api<List>('GET', '/apps');
    if (now.revision > list.value.revision) list.value = now;
  } catch {
    // 북마크 목록을 다음에 받을 때 다시 해 본다.
  } finally {
    asking = false;
  }
}
