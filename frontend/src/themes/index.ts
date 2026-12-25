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

export function resolve(id: string): Theme {
  return byId(id) ?? byId(systemDark.matches ? 'dark' : 'light')!;
}

/** CSS의 background에 그대로 쓴다. */
export const paint = (colors: string[]) => (colors.length > 1 ? `linear-gradient(120deg, ${colors.join(', ')})` : colors[0]!);

export function applyTheme(id: string) {
  choice = id;
  const theme = resolve(id);
  const root = document.documentElement;
  root.dataset.theme = theme.id;
  root.dataset.scheme = theme.scheme;
  root.style.colorScheme = theme.scheme;
  root.style.backgroundColor = theme.page[0]!;
  document.querySelector<HTMLMetaElement>('meta[name=theme-color]')!.content = theme.bar[0]!;
  root.style.setProperty('--bar', paint(theme.bar));
  root.style.setProperty('--page', paint(theme.page));
  root.style.setProperty('--glow', theme.glow ? '65%' : '0%');
  for (const [key, value] of Object.entries(theme.colors)) root.style.setProperty(`--${key}`, value);
  const first = (t: Theme) => ({ bg: t.page[0], bar: t.bar[0], scheme: t.scheme });
  try {
    localStorage.setItem(
      'onelink.theme',
      JSON.stringify({ id, fixed: byId(id) ? first(theme) : null, light: first(byId('light')!), dark: first(byId('dark')!) }),
    );
  } catch {
    // 저장소를 막아 둔 브라우저에서는 번쩍임 방지만 빠진다.
  }
}

/** 밝기를 바꿀 때 갈 테마. 네온에서 라이트로 갔다가 돌아오면 다시 네온이 되도록 떠난 테마를 기억한다. */
export function opposite(id: string): string {
  const now = resolve(id);
  const scheme = now.scheme === 'dark' ? 'light' : 'dark';
  try {
    localStorage.setItem(`onelink.last-${now.scheme}`, now.id);
    const last = byId(localStorage.getItem(`onelink.last-${scheme}`) ?? '');
    if (last?.scheme === scheme) return last.id;
  } catch {
    // 저장소를 막아 둔 브라우저에서는 기본 테마로 바꾼다.
  }
  return scheme;
}

export function savedTheme(): string {
  try {
    return JSON.parse(localStorage.getItem('onelink.theme') ?? 'null')?.id ?? 'system';
  } catch {
    return 'system';
  }
}

systemDark.addEventListener('change', () => applyTheme(choice));
