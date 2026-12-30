import { ref } from 'vue';
import { fill, type Language } from './text';

// 이 폴더에 언어 파일을 하나 추가하면 설정 화면에 자동으로 나타난다. 화면 코드에 쓴 한국어 문장이 번역의 열쇠다.
const files = import.meta.glob<Language>(['./*.ts', '!./index.ts', '!./text.ts', '!./*.test.ts'], { eager: true, import: 'default' });
const others = Object.fromEntries(Object.entries(files).map(([path, language]) => [path.slice(2, -3), language]));
export const languages = [{ id: 'ko', name: '한국어', mark: '가' }, ...Object.entries(others).map(([id, { name, mark }]) => ({ id, name, mark }))];

const KEY = 'onelink.language';
const known = (id: string | null) => languages.some((l) => l.id === id);
/** 브라우저가 원하는 언어 중 처음 맞는 것. 아는 언어가 없으면 영어 */
const fromBrowser = () => navigator.languages.map((l) => l.split('-')[0]!).find(known) ?? 'en';

export const locale = ref('ko');

/** 'system'이면 브라우저 언어를 따른다. */
export function applyLanguage(id: string) {
  locale.value = known(id) ? id : fromBrowser();
  document.documentElement.lang = locale.value;
  const manifest = locale.value === 'ko' ? '/manifest.webmanifest' : '/manifest.en.webmanifest';
  document.querySelector<HTMLLinkElement>('link[rel=manifest]')!.href = manifest;
  try {
    localStorage.setItem(KEY, id);
  } catch {
    // 저장소를 막아 둔 브라우저에서는 로그인 화면만 브라우저 언어로 나온다.
  }
}
export function savedLanguage(): string {
  try {
    return localStorage.getItem(KEY) ?? 'system';
  } catch {
    return 'system';
  }
}

/** t('북마크 {n}개', { n }) */
export const t = (text: string, values?: Record<string, string | number>) => fill(others[locale.value]?.messages[text] ?? text, values);

export const number = (value: number, digits = 0) => value.toLocaleString(locale.value, { maximumFractionDigits: digits });
export const formatDate = (iso: string, options: Intl.DateTimeFormatOptions) => new Date(iso).toLocaleString(locale.value, options);
/** '3일 전'처럼 지금과의 차이로 적는다. */
export function ago(iso: string): string {
  const minutes = Math.min(-1, (Date.parse(iso) - Date.now()) / 60_000);
  const [value, unit] = minutes > -60 ? [minutes, 'minute'] as const : minutes > -1440 ? [minutes / 60, 'hour'] as const : minutes > -43_200 ? [minutes / 1440, 'day'] as const : minutes > -525_600 ? [minutes / 43_200, 'month'] as const : [minutes / 525_600, 'year'] as const;
  return new Intl.RelativeTimeFormat(locale.value, { numeric: 'auto' }).format(Math.trunc(value), unit);
}
