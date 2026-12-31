import type { Component } from 'vue';
import { BookOpen, Briefcase, Clapperboard, CreditCard, House, MapPin, MessageCircle, Music, Plane, Search, Server, ShoppingBag, Smartphone, Users, Utensils } from '@lucide/vue';
import list from './apps.json';

/**
 * apps.json: 휴대폰에서 고를 수 있는 앱. 갈래("한국어|영어")마다 [아이폰 주소, "이름(한국어|영어|다른 이름…)", "사이트…", "안드로이드 패키지 이름 (웹 주소)"] 한 줄이다.
 * 앱을 더하거나 고칠 때는 이 파일만 고친다. 위키의 앱 목록은 guide/apps.py로 만든다. 주소는 사이트가 자기 화면에서 쓰는 것, 개발·결제사 문서,
 * 관리되는 공개 목록에서 확인한 것만 넣는다.
 * 여는 주소를 찾지 못한 앱은 앱 스토어 화면의 주소(itms-apps://apps.apple.com/kr/app/id번호)를 넣는다. 화면이 그렇다고 알린다.
 * 패키지 이름은 Play 스토어에서 확인한다. 안드로이드에는 이 이름으로 부르므로 여는 주소가 틀려도 그 앱의 스토어 화면이 나온다.
 * 뒤에 웹 주소를 적은 앱은 사이트가 assetlinks.json으로 앱을 밝힌 것이나 브라우저라 앱 주소 대신 웹 주소로 연다.
 * 사이트 앞의 =는 하위 도메인을 빼고, 뒤의 /는 그 경로부터 맞춘다는 뜻이다. www.와 m.은 떼고 견준다.
 */
export interface PhoneApp { url: string; ko: string; en: string; names: string[]; sites: string[]; /** 안드로이드 패키지 이름. 없으면 아이폰에만 있다 */ pack: string; /** 안드로이드에서 앱 주소 대신 쓰는 웹 주소 */ page: string }
/** icon은 아래 ICONS의 이름, color는 그 바탕색 */
export interface AppGroup { ko: string; en: string; icon: Component; color: string; apps: PhoneApp[] }
const ICONS: Record<string, Component> = { search: Search, chat: MessageCircle, users: Users, video: Clapperboard, music: Music, bag: ShoppingBag, food: Utensils, map: MapPin, plane: Plane, card: CreditCard, work: Briefcase, server: Server, book: BookOpen, home: House, phone: Smartphone };
export const GROUPS: AppGroup[] = (list as { group: string; icon: string; color: string; apps: string[][] }[]).map(({ group, icon, color, apps }) => {
  const [groupKo, groupEn] = group.split('|') as [string, string];
  return {
    ko: groupKo,
    en: groupEn,
    icon: ICONS[icon]!,
    color,
    apps: (apps as [string, string, string?, string?][]).map(([url, name, sites, android = '']) => {
      const [ko, en, ...others] = name.split('|') as [string, string, ...string[]];
      const [pack, page = ''] = android.split(' ') as [string, string?];
      return { url, ko, en, names: [ko, en, ...others], sites: sites ? sites.split(' ') : [], pack, page };
    }),
  };
});
export const APPS = GROUPS.flatMap((group) => group.apps);
