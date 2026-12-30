// 화면을 그리기 전에 지난번 테마의 바탕색을 먼저 칠해 번쩍임을 막는다. 값은 src/themes/index.ts가 저장한다.
try {
  const saved = JSON.parse(localStorage.getItem('onelink.theme') || 'null');
  if (saved) {
    const dark = matchMedia('(prefers-color-scheme: dark)').matches;
    const now = saved.fixed || (dark ? saved.dark : saved.light);
    document.documentElement.style.backgroundColor = now.bg;
    document.querySelector('meta[name=theme-color]').content = now.bar;
    document.documentElement.dataset.desktop = saved.desktop;
    document.documentElement.style.colorScheme = now.scheme;
  }
} catch {}
