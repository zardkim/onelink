import { createRouter, createWebHistory } from 'vue-router';
import { api, whenExpired, type AuthConfig } from './api';
import { t } from './i18n';
import { signedOut, store } from './store';
import { toast } from './toast';
import AuthView from './views/AuthView.vue';
import BoardView from './views/BoardView.vue';

/** 로그인 뒤 돌아갈 곳. 앱 안의 추가 화면만 받는다. */
export const nextPath = (next: unknown) => (typeof next === 'string' && /^\/add(\?|$)/.test(next) ? next : '/');

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    // 주소가 바뀌어도 화면을 다시 만들지 않도록 한 줄로 둔다.
    { path: '/:view(all|favorites|broken|c/\\d+)?', component: BoardView },
    { path: '/settings/:section?', component: () => import('./views/SettingsView.vue') },
    { path: '/status', component: () => import('./views/StatusView.vue') },
    { path: '/duplicates', component: () => import('./views/DuplicatesView.vue') },
    { path: '/organize', component: () => import('./views/OrganizeView.vue') },
    { path: '/add', component: () => import('./views/AddView.vue') },
    { path: '/login', component: AuthView, meta: { guest: true } },
    { path: '/signup', component: AuthView, meta: { guest: true } },
    { path: '/setup', component: AuthView, meta: { guest: true } },
    { path: '/:rest(.*)', redirect: '/' },
  ],
});

router.beforeEach(async (to) => {
  if (store.unreachable) return false;
  // 추가 화면은 공유받은 주소를 잃지 않도록 열어 둔다. 저장은 연결된 뒤에 된다.
  if (store.offline && to.path !== '/add' && to.matched[0]?.components?.default !== BoardView) {
    if (!to.meta.guest) toast(t('서버에 연결된 뒤에 열 수 있습니다.'), 'info');
    return '/';
  }
  if (store.me) return to.meta.guest ? nextPath(to.query.next) : true;
  store.config ??= await api<AuthConfig>('GET', '/auth/config');
  if (store.config.needs_setup) return to.path === '/setup' || '/setup';
  if (to.path === '/setup' || (to.path === '/signup' && !store.config.signup_enabled)) return '/login';
  // 북마클릿으로 연 추가 화면은 로그인한 뒤 이어서 보여 준다.
  return to.meta.guest ? true : { path: '/login', query: to.path === '/add' ? { next: to.fullPath } : {} };
});

whenExpired(() => {
  signedOut();
  router.replace('/login');
});
