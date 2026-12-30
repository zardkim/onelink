import { ref } from 'vue';
import type { Router } from 'vue-router';

interface InstallPrompt extends Event { prompt(): Promise<unknown> }

/** 브라우저가 설치 창을 띄울 수 있다고 알려 준 경우(Chrome·Edge·삼성 인터넷)에만 값이 있다. */
export const installPrompt = ref<InstallPrompt | null>(null);
export const installed = ref(
  matchMedia('(display-mode: standalone)').matches || !!(navigator as { standalone?: boolean }).standalone,
);
// 설정 화면은 나중에 불러오므로 앱이 시작할 때부터 듣고 있어야 놓치지 않는다.
addEventListener('beforeinstallprompt', (event) => {
  event.preventDefault();
  installPrompt.value = event as InstallPrompt;
});
addEventListener('appinstalled', () => {
  installPrompt.value = null;
  installed.value = true;
});

export function startWorker(router: Router) {
  if (!import.meta.env.PROD || !('serviceWorker' in navigator)) return;
  const worker = navigator.serviceWorker;
  let known = !!worker.controller;
  let checked = Date.now();
  /** 서버가 업데이트되어 이 창의 화면이 예전 것이 됨 */
  let old = false;
  /** 쓰던 내용을 잃지 않을 때만 새로 연다. 나머지는 다른 화면으로 갈 때 바뀐다. */
  const renew = () => {
    const busy = document.querySelector('dialog[open]') || (document.activeElement as HTMLInputElement | null)?.value;
    if (old && !busy && /^\/($|all$|favorites$|broken$|c\/)/.test(location.pathname)) location.reload();
  };
  worker.addEventListener('controllerchange', async () => {
    if (!known) return void (known = true); // 처음 설치된 것
    // 이 알림은 이전 버전의 파일을 지우기 전에 온다. 다 바뀔 때까지 기다린다.
    const next = worker.controller;
    if (next && next.state !== 'activated') await new Promise<void>((done) => next.addEventListener('statechange', () => done(), { once: true }));
    const mine = document.querySelector<HTMLScriptElement>('script[type=module][src]')!.src;
    old = !(await caches.match(mine)); // 새 버전의 파일만 남아 있다
    renew();
  });
  router.beforeEach((to, from) => {
    if (!old || to.fullPath === from.fullPath) return true;
    location.assign(to.fullPath);
    return false;
  });
  worker.register('/sw.js').then((made) => {
    // 설치한 앱은 며칠씩 닫지 않으므로 다시 볼 때 새 버전이 있는지 본다.
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState !== 'visible') return;
      renew();
      if (Date.now() - checked < 600_000) return;
      checked = Date.now();
      made.update().catch(() => {});
    });
  }).catch(() => {});
}
