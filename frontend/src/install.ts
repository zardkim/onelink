import { ref } from 'vue';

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

export function startWorker() {
  if (!import.meta.env.PROD || !('serviceWorker' in navigator)) return;
  navigator.serviceWorker.register('/sw.js').catch(() => {});
}
