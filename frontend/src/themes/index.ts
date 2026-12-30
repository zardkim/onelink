import type { Theme } from './types';

// 이 폴더에 테마 파일을 하나 추가하면 설정 화면에 자동으로 나타난다.
const files = import.meta.glob<Theme>(['./*.ts', '!./index.ts', '!./types.ts', '!./*.test.ts'], {
  eager: true,
  import: 'default',
});
export const themes = Object.values(files).sort((a, b) => a.order - b.order);

const byId = (id: string) => themes.find((t) => t.id === id);
const systemDark = matchMedia('(prefers-color-scheme: dark)');
let choice = 'system';
let look = 'mac';

export function resolve(id: string): Theme {
  return byId(id) ?? byId(systemDark.matches ? 'dark' : 'light')!;
}

/** CSS의 background에 그대로 쓴다. */
export const paint = (colors: string[]) => (colors.length > 1 ? `linear-gradient(120deg, ${colors.join(', ')})` : colors[0]!);

/** 위쪽 막대의 색(styles.css의 --glass-solid). 휴대폰의 상태 표시줄도 이 색이 된다. */
export const barOf = (theme: Theme, desktop: string) => (desktop === 'windows' && theme.scheme === 'light' ? '#eef2fa' : '#101528');

/** 색(테마)과 바탕화면의 모양을 화면에 입힌다. */
export function applyTheme(id: string, desktop: string) {
  choice = id;
  look = desktop;
  const theme = resolve(id);
  const root = document.documentElement;
  root.dataset.theme = theme.id;
  root.dataset.scheme = theme.scheme;
  root.dataset.desktop = desktop;
  root.style.colorScheme = theme.scheme;
  root.style.backgroundColor = theme.page[0]!;
  document.querySelector<HTMLMetaElement>('meta[name=theme-color]')!.content = barOf(theme, desktop);
  root.style.setProperty('--page', paint(theme.page));
  root.style.setProperty('--glow', theme.glow ? '65%' : '0%');
  for (const [key, value] of Object.entries(theme.colors)) root.style.setProperty(`--${key}`, value);
  const first = (t: Theme) => ({ bg: t.page[0], bar: barOf(t, desktop), scheme: t.scheme });
  try {
    localStorage.setItem(
      'onelink.theme',
      JSON.stringify({ id, desktop, fixed: byId(id) ? first(theme) : null, light: first(byId('light')!), dark: first(byId('dark')!) }),
    );
  } catch {
    // 저장소를 막아 둔 브라우저에서는 번쩍임 방지만 빠진다.
  }
}

export function savedTheme(): [id: string, desktop: string] {
  try {
    const saved = JSON.parse(localStorage.getItem('onelink.theme') ?? 'null');
    return [saved?.id ?? 'system', saved?.desktop ?? 'mac'];
  } catch {
    return ['system', 'mac'];
  }
}

systemDark.addEventListener('change', () => applyTheme(choice, look));
