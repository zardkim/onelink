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
    { path: '/help', component: () => import('./views/HelpView.vue') },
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

// 서버를 업데이트하면 열어 둔 화면이 찾는 옛 파일이 없다. 새 화면을 받아 가려던 곳을 연다.
router.onError((error, to) => {
  const KEY = 'onelink.reloaded';
  const again = sessionStorage.getItem(KEY) === to.fullPath; // 다시 받아도 안 되면 되풀이하지 않는다
  if (store.offline || again || !/dynamically imported module|importing a module|preload/i.test(String(error))) {
    sessionStorage.removeItem(KEY);
    return void toast(t('화면을 열지 못했습니다. 잠시 후 다시 해 주세요.'), 'bad');
  }
  sessionStorage.setItem(KEY, to.fullPath);
  location.assign(to.fullPath);
});
router.afterEach((to) => sessionStorage.getItem('onelink.reloaded') === to.fullPath && sessionStorage.removeItem('onelink.reloaded'));

whenExpired(() => {
  signedOut();
  router.replace('/login');
});
