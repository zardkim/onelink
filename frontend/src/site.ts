import { ref, watch } from 'vue';
import { api, type AuthConfig } from './api';

/** 관리자가 정한 이 사이트의 이름. 연결되지 않아도 마지막 이름을 보여 준다. */
const KEY = 'onelink.site';
const saved = () => {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null;
  }
};
export const site = ref(saved() || 'OneLink');
watch(site, (name) => {
  document.title = name;
  document.querySelector('meta[name=apple-mobile-web-app-title]')?.setAttribute('content', name);
  try {
    localStorage.setItem(KEY, name);
  } catch {
    // 다음에 열 때 서버에서 다시 받는다.
  }
}, { immediate: true });

export const loadSite = () => api<AuthConfig>('GET', '/auth/config', undefined, 4000).then((c) => (site.value = c.site_name || 'OneLink')).catch(() => {});
