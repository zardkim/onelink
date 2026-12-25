import { createRouter, createWebHistory } from 'vue-router';
import { api, whenExpired, type AuthConfig } from './api';
import { signedOut, store } from './store';
import AuthView from './views/AuthView.vue';
import BoardView from './views/BoardView.vue';

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: BoardView },
    { path: '/settings', component: () => import('./views/SettingsView.vue') },
    { path: '/login', component: AuthView, meta: { guest: true } },
    { path: '/signup', component: AuthView, meta: { guest: true } },
    { path: '/setup', component: AuthView, meta: { guest: true } },
    { path: '/:rest(.*)', redirect: '/' },
  ],
});

router.beforeEach(async (to) => {
  if (store.me) return to.meta.guest ? '/' : true;
  store.config ??= await api<AuthConfig>('GET', '/auth/config');
  if (store.config.needs_setup) return to.path === '/setup' || '/setup';
  if (to.path === '/setup' || (to.path === '/signup' && !store.config.signup_enabled)) return '/login';
  return to.meta.guest ? true : '/login';
});

whenExpired(() => {
  signedOut();
  router.replace('/login');
});
