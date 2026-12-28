import list from './apps.json';

/**
 * apps.json: 앱을 여는 주소가 공개된 앱. [주소, 이름(한국어|영어|다른 이름…), 사이트…]
 * 사이트가 자기 화면에서 쓰는 주소, 개발 문서, 결제사 문서, 최근까지 관리되는 공개 목록에서 확인한 것만 넣는다.
 * 사이트 앞의 =는 하위 도메인을 빼고, 뒤의 /는 그 경로부터 맞춘다는 뜻이다. www.와 m.은 떼고 견준다.
 */
export interface PhoneApp { url: string; ko: string; en: string; names: string[]; sites: string[] }
export const APPS: PhoneApp[] = (list as [string, string, string?][]).map(([url, name, sites]) => {
  const [ko, en, ...others] = name.split('|') as [string, string, ...string[]];
  return { url, ko, en, names: [ko, en, ...others], sites: sites?.split(' ') ?? [] };
});
